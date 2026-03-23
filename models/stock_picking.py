# -*- coding: utf-8 -*-
"""
Stock Picking - Coal Operations Integration
============================================
Handles GRN (incoming raw coal), production finalization, and dispatch.

Key rules (2026 Refinement):
- Weighbridge net weight = single source of truth
- MO internal moves = placeholders (qty=0)
- Real stock impact only on picking validation
- Incoming → Raw Coal Stock (direct routing)
- Outgoing → Requires approved COA / Samples
- Weights: Non-negative protection for gross/tare/net
"""

import logging
import re

from odoo import api, fields, models
from odoo.exceptions import ValidationError, UserError

_logger = logging.getLogger(__name__)




class StockPicking(models.Model):
    _inherit = 'stock.picking'

    # GATE PASS
    gate_pass_id = fields.Many2one('coal.gate.pass', string='Gate Pass')
    
    # QUALITY & SAMPLING
    sample_ids = fields.One2many('coal.sample', 'picking_id', string='Coal Samples')
    has_samples = fields.Boolean(compute='_compute_has_samples', store=True)
    x_sample_collected = fields.Boolean(compute='_compute_sample_collected', string='Sample Collected')

    quality_status = fields.Selection([
        ('no_check', 'No Check Needed'),
        ('pending', 'Pending Analysis'),
        ('approved', 'Quality Approved'),
        ('rejected', 'Quality Rejected'),
    ], string='Quality Status', compute='_compute_quality_status', store=True, default='no_check', tracking=True)
    
    coa_id = fields.Many2one('coal.coa', string='Certificate of Analysis')
    x_requires_coa = fields.Boolean(compute='_compute_requires_coa', string='Requires COA')

    # WEIGHBRIDGE DATA
    weighbridge_id = fields.Char(string='Weighbridge ID / Station')
    weighbridge_ticket = fields.Char(string='Weighbridge Ticket #', tracking=True)
    material_code = fields.Char(string='Material Code')

    # Weights (MT)
    first_weight = fields.Float(string='1st Weight (MT)', digits=(10, 3), tracking=True)
    first_weight_time = fields.Datetime(string='1st Weight Time')
    second_weight = fields.Float(string='2nd Weight (MT)', digits=(10, 3), tracking=True)
    second_weight_time = fields.Datetime(string='2nd Weight Time')
    
    # Results (MT)
    gross_weight = fields.Float(string='Gross Weight (MT)', compute='_compute_weights', store=True, digits=(10, 3), tracking=True)
    tare_weight = fields.Float(string='Tare Weight (MT)', compute='_compute_weights', store=True, digits=(10, 3), tracking=True)
    net_weight = fields.Float(string='Net Weight (MT)', compute='_compute_weights', store=True, digits=(10, 3), tracking=True)

    # MO Linkage
    production_id = fields.Many2one('mrp.production', string='Manufacturing Order', tracking=True)
    x_is_production_release = fields.Boolean(
        string='Is Production FGR', 
        default=False, 
        help='System flag indicating this is a Finished Goods Receipt.'
    )

    # QUALITY (FROM LAB ANALYSIS)
    lab_analysis_id = fields.Many2one('coal.lab.analysis', string='Lab Analysis Reference', 
                                      compute='_compute_lab_analysis', store=True)
    x_gcv_ar = fields.Float(string='GCV (AR)', related='lab_analysis_id.gcv_ar', readonly=True)
    x_total_moisture = fields.Float(string='TM %', related='lab_analysis_id.total_moisture_percent', readonly=True)
    x_ash_percent = fields.Float(string='Ash %', related='lab_analysis_id.ash_percent', readonly=True)

    @api.depends('origin')
    def _compute_lab_analysis(self):
        for rec in self:
            if rec.origin and 'LAB/' in rec.origin:
                # Origin format: "QC Approval: LAB/00084 (WH/MO/00170)"
                # Extract LAB code
                try:
                    parts = rec.origin.split('LAB/')
                    if len(parts) > 1:
                        lab_code = 'LAB/' + parts[1].split(' ')[0].strip('()')
                        lab = self.env['coal.lab.analysis'].search([('name', '=', lab_code)], limit=1)
                        rec.lab_analysis_id = lab.id if lab else False
                    else:
                        rec.lab_analysis_id = False
                except (IndexError, AttributeError, ValueError):
                    rec.lab_analysis_id = False
            else:
                rec.lab_analysis_id = False

    # ============================================
    # RECORD LIFECYCLE
    # ============================================
    def _force_sql_patch(self, move_ids, vals_dict):
        """
        Consolidated SQL Helper for Stock Picking:
        Bypasses Odoo's routing engine to prevent duplicate move creation on confirmed pickings.
        """
        if not move_ids or not vals_dict:
            return
        
        move_fields = self.env['stock.move']._fields
        line_fields = self.env['stock.move.line']._fields
        
        move_vals = {k: v for k, v in vals_dict.items() if k in move_fields}
        line_vals = {k: v for k, v in vals_dict.items() if k in line_fields}
        
        target_ids = tuple(move_ids) if len(move_ids) > 1 else (move_ids[0],)

        if move_vals:
            m_set_parts = [f"{k} = %s" for k in move_vals.keys()]
            m_params = list(move_vals.values()) + [target_ids]
            self.env.cr.execute(f"UPDATE stock_move SET {', '.join(m_set_parts)} WHERE id IN %s", tuple(m_params))
        
        if line_vals:
            l_set_parts = [f"{k} = %s" for k in line_vals.keys()]
            l_params = list(line_vals.values()) + [target_ids]
            self.env.cr.execute(f"UPDATE stock_move_line SET {', '.join(l_set_parts)} WHERE move_id IN %s", tuple(l_params))
        
        self.env.cr.flush()
        if move_vals:
            self.env['stock.move'].invalidate_model(list(move_vals.keys()))
        if line_vals:
            self.env['stock.move.line'].invalidate_model(list(line_vals.keys()))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('picking_type_id'):
                picking_type = self.env['stock.picking.type'].browse(vals['picking_type_id'])
                if picking_type.code == 'incoming':
                    # Auto-link Gate Pass
                    if not vals.get('gate_pass_id'):
                        origin = vals.get('origin')
                        partner_id = vals.get('partner_id')
                        gate_pass_id = self._find_gate_pass_logic(origin, partner_id, 'incoming')
                        if gate_pass_id:
                            vals['gate_pass_id'] = gate_pass_id
                    
                    # Route incoming to Raw Coal Stock (NOT Quarantine)
                    raw_coal_stock = self._get_raw_coal_stock_location()
                    if raw_coal_stock:
                        vals['location_dest_id'] = raw_coal_stock
                
                elif picking_type.code == 'outgoing':
                    if not vals.get('gate_pass_id'):
                        origin = vals.get('origin')
                        partner_id = vals.get('partner_id')
                        gate_pass_id = self._find_gate_pass_logic(origin, partner_id, 'outgoing')
                        if gate_pass_id:
                            vals['gate_pass_id'] = gate_pass_id
                
                # AUTO-DETECT PRODUCTION RELEASE (FGR)
                fgr_type = self.env.ref('coal_operations_community.picking_type_finished_goods_receipt', raise_if_not_found=False)
                if fgr_type and vals.get('picking_type_id') == fgr_type.id:
                    vals['x_is_production_release'] = True
        
        pickings = super(StockPicking, self).create(vals_list)
        
        # Post-create: Link MO if missing but present in moves
        for picking in pickings:
            if picking.x_is_production_release and not picking.production_id:
                mo_id = picking.move_ids.mapped('production_id')
                if mo_id:
                    picking.production_id = mo_id[0].id
        
        return pickings

    def write(self, vals):
        # Determine if weights are being updated
        weight_fields = ['first_weight', 'second_weight', 'net_weight']
        res = super().write(vals)
        for record in self:
            if record.picking_type_code == 'incoming' or record.x_is_production_release:
                # 1. Sync Weight to Move Quantities immediately
                if any(f in vals for f in weight_fields):
                    record._sync_weighbridge_to_moves()

                # 2. Auto-create sample on first weight entry (incoming only)
                if record.picking_type_code == 'incoming' and 'first_weight' in vals and vals.get('first_weight', 0) > 0 and not record.sample_ids:
                    record._create_auto_sample()
                
                # 3. Check for auto-validate if weight changes
                if 'second_weight' in vals or 'first_weight' in vals: 
                    # Postcommit ensures validation happens after current write is fully flushed/committed
                    self.env.cr.postcommit.add(record._attempt_auto_validate_grn)
            elif record.picking_type_code == 'outgoing':
                # Sync Weight to Move Quantities immediately for OUTGOING as well
                if any(f in vals for f in weight_fields):
                    record._sync_weighbridge_to_moves()
                    
                # Auto-create sample on second weight entry (Gross Weight for outgoing)
                if 'second_weight' in vals and vals.get('second_weight', 0) > 0 and not record.sample_ids:
                    record._create_auto_sample()
                
                if 'second_weight' in vals or 'first_weight' in vals: 
                    self.env.cr.postcommit.add(record._attempt_auto_validate_grn)
        
        if 'partner_id' in vals:
            for record in self:
                if record.picking_type_code == 'incoming' and record.state == 'draft':
                    raw_coal_stock = self._get_raw_coal_stock_location()
                    if raw_coal_stock:
                        record.location_dest_id = raw_coal_stock
        return res

    def _sync_weighbridge_to_moves(self):
        """
        Forces the 'Product Quantity' in the operations tab to match the Weighbridge reading.
        If Tare is not yet available, it uses Gross. If Tare is available, it uses Net.
        """
        for record in self:
            # Source of truth: Net Weight > 0, else Gross Weight
            truth_qty = record.net_weight if record.net_weight > 0 else record.gross_weight
            
            if truth_qty <= 0:
                continue

            for move in record.move_ids:
                # 2026 Fix: Only apply weight if product matches or if it's the only coal product
                p_code = (move.product_id.default_code or '').upper()
                is_coal = 'COAL' in p_code or 'ROM' in p_code or 'GRADE' in p_code
                
                # Check for product specific weighing (if material_code is set)
                if record.material_code and p_code != record.material_code.upper():
                    continue
                
                if is_coal:
                    _logger.info(f"Syncing weighbridge weight {truth_qty} to move {move.id}")
                    update_vals = {'quantity': truth_qty, 'picked': True}
                    
                    if record.picking_type_code == 'incoming' and move.purchase_line_id:
                        update_vals['product_uom_qty'] = move.purchase_line_id.product_qty
                    elif record.picking_type_code == 'outgoing' and move.sale_line_id:
                        update_vals['product_uom_qty'] = move.sale_line_id.product_uom_qty
                    elif move.product_uom_qty <= 0:
                        update_vals['product_uom_qty'] = truth_qty

                    record._force_sql_patch([move.id], update_vals)

    # ============================================
    # LOCATION HELPERS
    # ============================================
    def _get_raw_coal_stock_location(self):
        """Returns the Raw Coal Stock location ID for incoming shipments."""
        loc = self.env['stock.location'].search([
            ('name', '=', 'Raw Coal Stock'),
            ('usage', '=', 'internal'),
            ('active', '=', True)
        ], limit=1)
        if loc:
            return loc.id
        # Fallback to default Stock
        loc = self.env.ref('stock.stock_location_stock', raise_if_not_found=False)
        return loc.id if loc else False

    def _get_quarantine_location(self, product):
        """
        REMOVED: Quarantine is no longer used in the active path.
        Returns the final stock location as a fallback for any legacy logic.
        """
        return self._get_final_location(product)


    def _get_final_location(self, product):
        """Get the final stock location for a finished product."""
        if not product:
            return False
        p_code = (product.default_code or '').upper()
        p_name = (product.name or '').upper()

        loc_map = {
            'GRADE-A-COARSE': 'coal_operations_community.location_fg_grade_a_coarse',
            'GRADE-A-FINE': 'coal_operations_community.location_fg_grade_a_fine',
            'GRADE-B-COARSE': 'coal_operations_community.location_fg_grade_b_coarse',
            'GRADE-B-FINE': 'coal_operations_community.location_fg_grade_b_fine',
            'REJECT': 'coal_operations_community.location_primary_reject_stock',
            'REJECT-WIP': 'coal_operations_community.location_primary_reject_stock',
        }

        # EXACT MATCH: Mapping to Final Storage
        xmlid = loc_map.get(p_code)
        if xmlid:
            loc = self.env.ref(xmlid, raise_if_not_found=False)
            if loc:
                return loc

        # Fallback to standard stock
        return self.env.ref('stock.stock_location_stock', raise_if_not_found=False)

    # ============================================
    # COMPUTED FIELDS
    # ============================================
    @api.depends('sample_ids', 'sample_ids.state')
    def _compute_has_samples(self):
        for record in self:
            record.has_samples = bool(record.sample_ids)

    @api.depends('sample_ids', 'sample_ids.state')
    def _compute_sample_collected(self):
        """Checks if at least one sample has been moved to 'collected' or further."""
        for record in self:
            record.x_sample_collected = any(s.state not in ['draft'] for s in record.sample_ids)

    @api.depends('first_weight', 'second_weight', 'picking_type_code', 'x_is_production_release')
    def _compute_weights(self):
        """Hardened Weight Calculation with Non-Negative Protection"""
        for record in self:
            # Determine Gross vs Tare based on direction
            if record.picking_type_code in ('incoming', 'internal') or record.x_is_production_release:
                gross = record.first_weight
                tare = record.second_weight
            else:
                # Dispatch / Outgoing
                tare = record.first_weight
                gross = record.second_weight

            record.gross_weight = max(0.0, gross)
            record.tare_weight = max(0.0, tare)
            
            # Net cannot be negative even if weights are entered in wrong order
            if record.gross_weight > 0 and record.tare_weight > 0:
                record.net_weight = max(0.0, record.gross_weight - record.tare_weight)
            else:
                record.net_weight = 0.0

    @api.depends('picking_type_code')
    def _compute_requires_coa(self):
        for record in self:
            record.x_requires_coa = (record.picking_type_code == 'outgoing')

    @api.depends('sample_ids', 'sample_ids.state', 'picking_type_code')
    def _compute_quality_status(self):
        for record in self:
            if record.picking_type_code != 'incoming':
                record.quality_status = 'no_check'
                continue
            
            if not record.sample_ids:
                record.quality_status = 'pending'
            else:
                if any(s.state == 'fail' for s in record.sample_ids):
                    record.quality_status = 'rejected'
                elif any(s.state == 'pass' for s in record.sample_ids):
                    record.quality_status = 'approved'
                else:
                    record.quality_status = 'pending'

    # ============================================
    # VALIDATION (CORE INTEGRATION LOGIC)
    # ============================================
    def button_validate(self):
        """Override to prepare FGR/GRN/Delivery before standard Odoo validation."""
        for record in self:
            if record.picking_type_code == 'incoming':
                is_coal = any(m.product_id.default_code in ['RAW-COAL', 'ROM-COAL'] for m in record.move_ids)
                if is_coal:
                    target_loc = self.env.ref('coal_operations_community.location_raw_qc', raise_if_not_found=False)
                    if not target_loc:
                        target_loc = self.env['stock.location'].search([('name', '=', 'Raw Coal (Under QC)')], limit=1)
                    if target_loc and record.location_dest_id != target_loc:
                        self.env.cr.execute("UPDATE stock_picking SET location_dest_id = %s WHERE id = %s", (target_loc.id, record.id))
                        record._force_sql_patch(record.move_ids.ids, {'location_dest_id': target_loc.id})
                        record.invalidate_recordset(['location_dest_id'])
                record._prepare_grn_for_validation()

            elif record.picking_type_code == 'outgoing':
                is_coal = any(m.product_id.default_code and 'COAL' in m.product_id.default_code.upper() for m in record.move_ids)
                if is_coal:
                    if record.net_weight <= 0:
                        raise UserError(
                            "⚠️ Weighbridge Validation Required\n\n"
                            "This is a Dispatch transfer.\n"
                            "You must enter Gross and Tare weights before validating."
                        )
                    if not record.coa_id or record.coa_id.state != 'approved':
                        raise UserError(
                            "🚨 Missing Certificate of Analysis\n\n"
                            "This delivery requires an Approved Certificate of Analysis (COA) to dispatch.\n"
                            "Ensure the Lab Analysis has been completed and the COA approved."
                        )
                    record._prepare_delivery_for_validation()

        return super(StockPicking, self.with_context(
            skip_sanity_check=True,
            skip_backorder=True,
        )).button_validate()

    # ============================================
    # FGR (FINISHED GOODS RECEIPT) VALIDATION
    # ============================================

    def _prepare_fgr_for_validation(self):
        """
        Prepares an FGR picking for validation.
        Uses the same simple ORM pattern as GRN — no SQL for quantities or lots.
        """

    def _prepare_delivery_for_validation(self):
        """Ensures outgoing Delivery has set quantities from weighbridge."""
        self.ensure_one()
        for move in self.move_ids:
            if move.product_id.tracking not in ['lot', 'serial']:
                continue

            qty_done = self.net_weight if self.net_weight > 0 else move.product_uom_qty
            
            if not move.move_line_ids:
                # Need lot assignment from stock to dispatch, skip if none available.
                pass
            else:
                for line in move.move_line_ids:
                    if line.quantity <= 0:
                        line.quantity = qty_done

    def _prepare_grn_for_validation(self):
        """Ensures incoming GRN has lot assigned and correct quantities."""
        self.ensure_one()
        for move in self.move_ids:
            if move.product_id.tracking not in ['lot', 'serial']:
                continue

            qty_done = self.net_weight if self.net_weight > 0 else move.product_uom_qty
            
            # Find lot from existing sample or create one
            lot = self._find_or_create_lot_for_move(move)
            
            if not move.move_line_ids:
                self.env['stock.move.line'].create({
                    'picking_id': self.id,
                    'move_id': move.id,
                    'product_id': move.product_id.id,
                    'product_uom_id': move.product_uom.id,
                    'location_id': self.location_id.id,
                    'location_dest_id': self.location_dest_id.id,
                    'lot_id': lot.id if lot else False,
                    'quantity': qty_done,
                })
            else:
                for line in move.move_line_ids:
                    if not line.lot_id and lot:
                        line.lot_id = lot.id
                    if line.quantity <= 0:
                        line.quantity = qty_done

    def _find_or_create_lot_for_move(self, move):
        """Finds existing lot from sample or creates one for incoming GRN."""
        if self.sample_ids:
            for sample in self.sample_ids:
                if sample.lot_id and sample.lot_id.product_id == move.product_id:
                    return sample.lot_id
        for line in move.move_line_ids:
            if line.lot_id:
                return line.lot_id
        lot_name = f"{self.name or 'GRN'}-{self.create_date.strftime('%Y%m%d')}"
        lot = self.env['stock.lot'].search([
            ('name', '=', lot_name),
            ('product_id', '=', move.product_id.id)
        ], limit=1)
        if not lot:
            lot = self.env['stock.lot'].create({
                'name': lot_name,
                'product_id': move.product_id.id,
                'company_id': self.company_id.id,
                'supplier_id': self.partner_id.id if self.partner_id else False,
            })
        return lot


    # ============================================
    # AUTO-VALIDATION
    # ============================================
    def _attempt_auto_validate_grn(self):
        """
        CONSERVATIVE AUTO-VALIDATOR (March 2026 Protection):
        Only validates if weights are full AND quality is explicitly PASSED.
        Failure to validate is logged but not shown as an error to prevent blocking users.
        """
        for record in self:
            if record.first_weight <= 0 or record.second_weight <= 0:
                continue
                
            if record.state not in ['assigned']:
                continue

            # Incoming Raw Coal requires COMPLETED and PASSED samples
            if record.picking_type_code == 'incoming':
                if not record.sample_ids: 
                    continue
                if any(s.state != 'pass' for s in record.sample_ids):
                    continue
            
            # FGR requires Approved Quality Status
            elif record.x_is_production_release:
                if record.quality_status != 'approved':
                    continue
            
            else:
                continue # Safety skip for all other types (Dispatch requires manual verification)

            # Execution logic
            if record.move_ids:
                try:
                    # 2026 Polish: Explicitly check for blockages before attempting validation
                    if record.state != 'assigned':
                         record.action_assign()
                    
                    if record.state == 'assigned':
                        # We use sudo() to ensure background processing isn't blocked by ACLs
                        res = record.sudo().button_validate()
                        # If standard Odoo returns a wizard (dict), the auto-validation is incomplete
                        if isinstance(res, dict):
                            _logger.info(f"Auto-validate for {record.name} deferred: Wizard required.")
                        else:
                            _logger.info(f"Auto-validate successful for {record.name}")
                except Exception as e:
                    # Log with full stack for debugging but don't crash the write()
                    _logger.error(f"Industrial Auto-validate CRASH for {record.name}: {str(e)}", exc_info=True)

    # ============================================
    # SAMPLE & LOT CREATION
    # ============================================
    def _create_auto_sample(self):
        """Auto-create Lot and Sample on first weight entry."""
        self.ensure_one()
        lot_id = False
        product_id = False
        
        for move in self.move_ids:
            # 2026 Constraint: Only coal categories trigger auto-sampling
            is_coal = 'Coal' in (move.product_id.categ_id.name or '')
            if is_coal:
                product_id = move.product_id.id
                # Use self.name to ensure lot uniqueness per picking
                lot_name = f"{self.name or 'GRN'}-{fields.Date.today().strftime('%Y%m%d')}"
                
                existing_lot = self.env['stock.lot'].search([
                    ('name', '=', lot_name),
                    ('product_id', '=', product_id)
                ], limit=1)
                if not existing_lot:
                    existing_lot = self.env['stock.lot'].create({
                        'name': lot_name, 
                        'product_id': product_id, 
                        'company_id': self.company_id.id,
                        'supplier_id': self.partner_id.id if self.partner_id else False,
                    })
                lot_id = existing_lot.id
                break
        
        if product_id and not self.sample_ids:
            # Set dynamic sample_type and notes based on picking
            sample_type = 'raw_feed' if self.picking_type_code == 'incoming' else 'loading'
            trigger_weight = self.first_weight if self.picking_type_code == 'incoming' else self.second_weight
            
            self.env['coal.sample'].create({
                'picking_id': self.id,
                'lot_id': lot_id,
                'sample_type': sample_type,
                'product_id': product_id,
                'notes': f"Auto-created from Weighbridge {'1st' if self.picking_type_code == 'incoming' else '2nd'} Weight: {trigger_weight} MT"
            })
            self.message_post(body="Coal Sample automatically created after Gross Weight entry.")

    # ============================================
    # GATE PASS
    # ============================================
    def _find_gate_pass_logic(self, origin, partner_id, picking_type_code='incoming'):
        dom = [('state', 'in', ['checked_in', 'approved', 'draft', 'completed'])]
        
        if picking_type_code == 'incoming':
            if hasattr(self, 'purchase_id') and self.purchase_id:
                gp = self.env['coal.gate.pass'].search(dom + [('purchase_order_id', '=', self.purchase_id.id)], order='id desc', limit=1)
                if gp: return gp.id
                
            if origin:
                po = self.env['purchase.order'].search([('name', '=', origin)], limit=1)
                if po:
                    gp = self.env['coal.gate.pass'].search(dom + [('purchase_order_id', '=', po.id)], order='id desc', limit=1)
                    if gp: return gp.id
                    
        elif picking_type_code == 'outgoing':
            if hasattr(self, 'sale_id') and self.sale_id:
                gp = self.env['coal.gate.pass'].search(dom + [('sale_order_id', '=', self.sale_id.id)], order='id desc', limit=1)
                if gp: return gp.id
                
            if origin:
                so = self.env['sale.order'].search([('name', '=', origin)], limit=1)
                if so:
                    gp = self.env['coal.gate.pass'].search(dom + [('sale_order_id', '=', so.id)], order='id desc', limit=1)
                    if gp: return gp.id
                    
        return False

    def action_find_gate_pass(self):
        for record in self:
            gp_id = self._find_gate_pass_logic(record.origin, record.partner_id.id if record.partner_id else False, record.picking_type_code)
            if gp_id:
                record.gate_pass_id = gp_id
            else:
                return {
                    'type': 'ir.actions.client', 
                    'tag': 'display_notification',
                    'params': {'title': 'Not Found', 'message': 'No active Gate Pass found for this Order.', 'type': 'warning', 'sticky': False}
                }

    @api.onchange('origin', 'partner_id')
    def _onchange_origin_gate_pass(self):
        if self.picking_type_code in ['incoming', 'outgoing']: 
            if not self.gate_pass_id:
                gp_id = self._find_gate_pass_logic(self.origin, self.partner_id.id if self.partner_id else False, self.picking_type_code)
                if gp_id: self.gate_pass_id = gp_id
                
        if self.picking_type_code == 'incoming':
            raw_coal_stock = self._get_raw_coal_stock_location()
            if raw_coal_stock:
                self.location_dest_id = raw_coal_stock
        return {}


class StockPickingType(models.Model):
    _inherit = 'stock.picking.type'

    count_picking_to_weigh = fields.Integer(compute='_compute_picking_count_coal')

    def _compute_picking_count_coal(self):
        for record in self:
            # Count pickings that have a first weight but no second weight (Waiting at bridge)
            # Or picking that ARE production releases/GRNs but have no weights yet
            record.count_picking_to_weigh = self.env['stock.picking'].search_count([
                ('picking_type_id', '=', record.id),
                ('state', 'not in', ['done', 'cancel']),
                '|',
                '&', ('first_weight', '>', 0), ('second_weight', '=', 0),
                '&', ('x_is_production_release', '=', True), ('net_weight', '=', 0)
            ])

    def get_action_picking_tree_to_weigh(self):
        action = self.env["ir.actions.actions"]._for_xml_id("stock.action_picking_tree_all")
        action['domain'] = [
            ('picking_type_id', '=', self.id),
            ('state', 'not in', ['done', 'cancel']),
            '|',
            '&', ('first_weight', '>', 0), ('second_weight', '=', 0),
            '&', ('x_is_production_release', '=', True), ('net_weight', '=', 0)
        ]
        action['context'] = dict(self.env.context, default_picking_type_id=self.id)
        action['name'] = f'To Weigh: {self.name}'
        return action
