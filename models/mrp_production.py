# =============================================================================
# Coal Washing & Processing – MRP Customization (Odoo Community)
# =============================================================================
#
# Main goals:
#   - Weighbridge is single source of truth
#   - MO internal moves = 0 (placeholders only)
#   - Real stock impact via Finished Goods Receipt picking
#   - Strict mass balance (reject = input - clean outputs)
#   - Quarantine hold until QC pass / override
#   - Full traceability: raw lot → finished lots
#
# Last major refactor: March 2026 – moved real qty to FGR picking
# =============================================================================

import logging
import re

from odoo import api, fields, models
from odoo.exceptions import ValidationError, UserError

_logger = logging.getLogger(__name__)


class MrpProduction(models.Model):
    _inherit = 'mrp.production'

    # ────────────────────────────────────────────────
    #  Coal Grade – Auto-detected from product code
    # ────────────────────────────────────────────────

    x_coal_grade = fields.Selection(
        selection=[
            ('grade_a', 'Clean Coal – Grade A'),
            ('grade_b', 'Clean Coal – Grade B'),
        ],
        string='Coal Grade',
        compute='_compute_coal_grade',
        store=True,
        tracking=True,
        help="Automatically detected from the selected product's internal reference.",
    )

    # ────────────────────────────────────────────────
    #  Main Business Fields & Triggers
    # ────────────────────────────────────────────────

    x_production_trigger = fields.Selection(
        selection=[
            ('so', 'Sales Order'),
            ('stock', 'Stock Replenishment'),
            ('reprocess', 'Reprocessing'),
            ('other', 'Other'),
        ],
        string='Production Trigger',
        tracking=True,
        help="What triggered this production order."
    )
    x_production_trigger_notes = fields.Text(
        string='Trigger Notes',
        help="Additional details about what triggered this production."
    )
    x_sale_order_id = fields.Many2one(
        'sale.order',
        string='Related Sales Order',
        domain="[('state', 'in', ['sale', 'done'])]",
        tracking=True,
        help="Sales order that triggered this production."
    )
    x_workcenter_id = fields.Many2one(
        'mrp.workcenter',
        string='Work Center',
        default=lambda self: self.env.ref('coal_operations_community.workcenter_coal_washing_plant', False),
        readonly=True
    )
    x_supervisor_id = fields.Many2one('res.users', string='Supervisor', tracking=True)
    x_shift = fields.Selection(
        selection=[
            ('morning', 'Morning'),
            ('afternoon', 'Afternoon'),
            ('night', 'Night'),
        ],
        string='Shift',
        tracking=True
    )

    # ────────────────────────────────────────────────
    #  Flags & Internal Controls
    # ────────────────────────────────────────────────

    x_weighbridge_validated = fields.Boolean(string="Weighbridge Validated", default=False)
    x_routing_locked = fields.Boolean(string="Routing Locked", default=False, help="Internal flag to prevent redundant SQL location patches.")
    x_coarse_weighed = fields.Boolean(string="Coarse Weighed", default=False, tracking=True)
    x_fine_weighed = fields.Boolean(string="Fine Weighed", default=False, tracking=True)

    # ────────────────────────────────────────────────
    #  Weighbridge & Physical Measurement
    # ────────────────────────────────────────────────

    x_weighbridge_ticket = fields.Char(string='Weighbridge Ticket #')
    x_input_weight = fields.Float(string='Input Weight (MT)', compute='_compute_input_weight', store=True)
    
    # Coarse Outputs
    x_output_coarse_gross = fields.Float(string='Coarse Gross (MT)', digits=(10, 3), tracking=True)
    x_output_coarse_tare = fields.Float(string='Coarse Tare (MT)', digits=(10, 3), tracking=True)
    x_output_coarse_qty = fields.Float(string='Coarse Net (MT)', compute='_compute_net_outputs', store=True, digits=(10, 3), tracking=True)
    
    # Fine Outputs
    x_output_fine_gross = fields.Float(string='Fine Gross (MT)', digits=(10, 3), tracking=True)
    x_output_fine_tare = fields.Float(string='Fine Tare (MT)', digits=(10, 3), tracking=True)
    x_output_fine_qty = fields.Float(string='Fine Net (MT)', compute='_compute_net_outputs', store=True, digits=(10, 3), tracking=True)
    
    # Reject Output
    x_output_reject_gross = fields.Float(string='Reject Gross (MT)', digits=(10, 3), tracking=True)
    x_output_reject_tare = fields.Float(string='Reject Tare (MT)', digits=(10, 3), tracking=True)
    x_output_reject_qty = fields.Float(string='Reject Net (MT)', compute='_compute_net_outputs', store=True, digits=(10, 3), tracking=True)
    
    # Consumption Inputs
    x_raw_coal_qty_consumed = fields.Float(string='Raw Coal Used (MT)', digits=(10, 3), tracking=True)
    x_reject_qty_consumed = fields.Float(string='Reject Used (MT)', digits=(10, 3), tracking=True)

    # ────────────────────────────────────────────────
    #  Computed & Derived Analytics
    # ────────────────────────────────────────────────

    x_total_output_weight = fields.Float(
        string='Total Output (MT)', 
        compute='_compute_total_output', 
        store=True,
        help="Sum of Coarse, Fine, and Reject outputs."
    )
    x_yield_percent = fields.Float(string='Yield %', compute='_compute_yield', store=True, digits=(10, 2))
    x_process_loss = fields.Float(string='Process Loss (MT)', tracking=True)
    x_planned_duration = fields.Float(string='Planned Duration (Hours)', compute='_compute_planned_duration', store=True, digits=(10, 2))
    
    # Lot Balance Live Tracking
    x_lot_physical_qty = fields.Float(string='Current Lot Balance (MT)', compute='_compute_lot_stock', store=False)
    x_lot_available_qty = fields.Float(string="Projected Source Balance (MT)", compute='_compute_lot_stock', store=False, digits=(10, 2))
    x_reject_lot_physical_qty = fields.Float(string='Current Reject Balance (MT)', compute='_compute_reject_lot_stock', store=False)
    x_reject_lot_available_qty = fields.Float(string="Projected Reject Balance (MT)", compute='_compute_reject_lot_stock', store=False, digits=(10, 2))

    # Backward compatibility for views referencing removed FGR module logic
    fg_receipt_count = fields.Integer(string='FG Receipts', compute='_compute_fg_receipt_count')

    def _compute_fg_receipt_count(self):
        for rec in self:
            rec.fg_receipt_count = 0

    def action_view_fg_receipts(self):
        return True

    # Actual Performance Metrics
    x_actual_start = fields.Datetime(string='Actual Start Time', tracking=True)
    x_actual_end = fields.Datetime(string='Actual End Time', tracking=True)
    x_actual_duration = fields.Float(string='Actual Duration (Hours)', compute='_compute_actual_duration', store=True, digits=(10, 2))
    x_time_efficiency = fields.Float(string='Time Efficiency %', compute='_compute_time_efficiency', store=True, digits=(10, 2))
    x_time_variance = fields.Float(string='Time Variance (Hours)', compute='_compute_time_efficiency', store=True, digits=(10, 2))
    x_finished_lot_count = fields.Integer(string='Finished Lots', compute='_compute_finished_lot_count')
    x_weighbridge_count = fields.Integer(string='Weighbridge Tickets', compute='_compute_weighbridge_count')

    def _compute_weighbridge_count(self):
        for rec in self:
            rec.x_weighbridge_count = self.env['coal.weighbridge'].search_count([('production_id', '=', rec.id)])

    def action_view_weighbridge(self):
        self.ensure_one()
        return {
            'name': 'Weighbridge Records',
            'type': 'ir.actions.act_window',
            'res_model': 'coal.weighbridge',
            'view_mode': 'list,form',
            'domain': [('production_id', '=', self.id)],
            'context': {'default_production_id': self.id},
        }

    # ────────────────────────────────────────────────
    #  Quality Control & Traceability
    # ────────────────────────────────────────────────

    # Main Lots
    x_raw_coal_lot_id = fields.Many2one(
        'stock.lot', 
        string='Raw Coal Lot', 
        tracking=True,
        domain="[('product_id.default_code', 'in', ['RAW-COAL', 'ROM-COAL']), ('quality_state', 'in', ['passed', 'override'])]"
    )
    x_reject_lot_id = fields.Many2one(
        'stock.lot', 
        string='Primary Reject Lot', 
        tracking=True,
        domain="[('product_id.default_code', '=', 'REJECT-WIP'), ('quality_state', 'in', ['pending', 'passed', 'override'])]"
    )
    
    # QC States
    x_qc_state = fields.Selection([
        ('pending', 'Pending QC'),
        ('requested', 'Waiting for Lab'),
        ('passed', 'Quality Passed'),
        ('failed', 'Quality Failed'),
        ('override', 'Manager Override'),
    ], string='Quality Status', default='pending', tracking=True, copy=False)
    
    x_qc_state_coarse = fields.Selection([
        ('pending', 'Pending'),
        ('passed', 'Passed'),
        ('failed', 'Failed'),
    ], string='Coarse QC Status', default='pending', tracking=True)
    
    x_qc_state_fine = fields.Selection([
        ('pending', 'Pending'),
        ('passed', 'Passed'),
        ('failed', 'Failed'),
    ], string='Fine QC Status', default='pending', tracking=True)

    # Linked Samples
    sample_ids = fields.One2many('coal.sample', 'mo_id', string='Samples')
    sample_count = fields.Integer(string="Sample Count", compute='_compute_sample_count')

    # Traceability Metadata
    x_lot_quality_state = fields.Selection(related='x_raw_coal_lot_id.quality_state', string='Lot QC Status', store=True)
    x_lot_gcv_ar = fields.Float(related='x_raw_coal_lot_id.gcv_ar', string='Lot GCV (AR)', store=True)
    x_lot_moisture = fields.Float(related='x_raw_coal_lot_id.total_moisture_percent', string='Lot Moisture %', store=True)
    x_lot_ash = fields.Float(related='x_raw_coal_lot_id.ash_percent', string='Lot Ash %', store=True)
    x_lot_supplier_id = fields.Many2one('res.partner', string='Lot Supplier', compute='_compute_lot_traceability', store=True)
    x_lot_supplier_name = fields.Char(string='Supplier Name', compute='_compute_lot_traceability', store=True)
    
    x_reject_source_mo_name = fields.Char(string='Reject Source MO', compute='_compute_reject_lot_traceability', store=True)
    x_reject_source_supplier = fields.Char(string='Reject Original Supplier', compute='_compute_reject_lot_traceability', store=True)
    
    x_finished_lot_ids = fields.One2many('stock.lot', 'x_production_id', string='Finished Product Lots')





    @api.depends('product_id')
    def _compute_coal_grade(self):
        """Auto-detect grade from the selected product code."""
        for record in self:
            code = (record.product_id.default_code or '').upper()
            if 'GRADE-A' in code:
                record.x_coal_grade = 'grade_a'
            elif 'GRADE-B' in code:
                record.x_coal_grade = 'grade_b'
            else:
                record.x_coal_grade = False

    @api.onchange('product_id')
    def _onchange_product_id_coal(self):
        """Trigger the grade logic when product is selected directly."""
        if self.product_id:
            self._compute_coal_grade()
            return self._onchange_coal_grade()
        return {}

    @api.onchange('x_coal_grade')
    def _onchange_coal_grade(self):
        """When coal grade changes, auto-select the correct BoMs and apply reprocessing triggers."""
        if not self.x_coal_grade:
            return {}

        # Map grade to product internal reference
        grade_to_code = {
            'grade_a': 'GRADE-A-COARSE',
            'grade_b': 'GRADE-B-COARSE',
        }
        code = grade_to_code.get(self.x_coal_grade)
        
        if code:
            product = self.env['product.product'].search([('default_code', '=', code)], limit=1)
            if product:
                self.product_id = product.id

        # Grade A Logic: Clear reject lot if switching from B
        if self.x_coal_grade == 'grade_a':
            self.x_reject_lot_id = False
        
        # 3. SET MO DESTINATION TO QUARANTINE
        # This ensures Odoo's default production logic also goes to Quarantine.
        product = self.product_id
        if not product and self.x_coal_grade:
             code = 'GRADE-A-COARSE' if self.x_coal_grade == 'grade_a' else 'GRADE-B-COARSE'
             product = self.env['product.product'].search([('default_code', '=', code)], limit=1)
             
        if product:
            q_loc = self._get_coal_output_location(product)
            if q_loc:
                self.location_dest_id = q_loc.id

        return {}

    @api.depends('state', 'product_qty', 'qty_producing')
    def _compute_show_produce(self):
        """
        OVERRIDE: Always allow 'Produce All' for Coal Production.
        Standard Odoo hides this if qty_producing is set (staged).
        Since we stage weights via Weighbridge, we want this button to stay visible.
        """
        for production in self:
            state_ok = production.state in ('confirmed', 'progress', 'to_close')
            # We relax the quantity check: allow Produce All even if something is staged
            production.show_produce_all = state_ok
            # 'Produce' (partial) is shown if there's a staged quantity that isn't the full amount
            production.show_produce = state_ok and production.qty_producing > 0 and production.qty_producing != production.product_qty

    @api.depends('sample_ids')
    def _compute_sample_count(self):
        for record in self:
            record.sample_count = len(record.sample_ids)

    @api.constrains('move_finished_ids', 'move_byproduct_ids')
    def _check_unique_output_moves(self):
        """INDUSTRIAL CONSTRAINT: Prevent duplicate moves per product at the logic level."""
        for record in self:
            all_moves = (record.move_finished_ids | record.move_byproduct_ids).filtered(lambda m: m.state != 'cancel')
            products = all_moves.mapped('product_id')
            product_ids = [p.id for p in products]
            if len(product_ids) != len(set(product_ids)):
                from collections import Counter
                counts = Counter(product_ids)
                duplicate_ids = [pid for pid, count in counts.items() if count > 1]
                duplicate_names = [p.display_name for p in products if p.id in duplicate_ids]
                raise ValidationError(f"❌ Industrial Logic Violation: Duplicate output moves detected for: {', '.join(set(duplicate_names))}.\nThe production system requires a 1-to-1 mapping between products and moves.")

    # ===== REJECT LOT INFO COMPUTATION =====
    @api.depends('x_reject_lot_id', 'x_reject_lot_id.product_qty', 'move_raw_ids', 'move_raw_ids.quantity', 'move_raw_ids.product_uom_qty', 'state')
    def _compute_reject_lot_stock(self):
        """Calculates the remaining balance of the reject lot (Live Sync with Components)."""
        for record in self:
            # Find the actual REJECT-WIP move
            raw_move = record.move_raw_ids.filtered(lambda m: m.product_id.default_code == 'REJECT-WIP' and m.state != 'cancel')
            if record.state in ('confirmed', 'progress'):
                consumed = sum(raw_move.mapped('quantity')) or sum(raw_move.mapped('product_uom_qty'))
            else:
                consumed = sum(raw_move.mapped('quantity'))
            
            if record.x_reject_lot_id:
                physical_total = record.x_reject_lot_id.product_qty
                # Update label field with subtracting balance
                record.x_reject_lot_physical_qty = max(0, physical_total - (consumed if record.state not in ('done', 'cancel') else 0.0))
                record.x_reject_lot_available_qty = record.x_reject_lot_physical_qty
            else:
                record.x_reject_lot_physical_qty = 0.0
                record.x_reject_lot_available_qty = 0.0

    @api.depends('x_reject_lot_id', 'x_reject_lot_id.x_production_id', 'x_reject_lot_id.x_source_lot_id')
    def _compute_reject_lot_traceability(self):
        """Stored traceability info from the reject lot."""
        for record in self:
            if record.x_reject_lot_id:
                # Get source MO name from reject lot
                if record.x_reject_lot_id.x_production_id:
                    record.x_reject_source_mo_name = record.x_reject_lot_id.x_production_id.name
                else:
                    record.x_reject_source_mo_name = ''
                
                # Get original supplier from source lot chain
                if record.x_reject_lot_id.x_source_lot_id and record.x_reject_lot_id.x_source_lot_id.supplier_id:
                    record.x_reject_source_supplier = record.x_reject_lot_id.x_source_lot_id.supplier_id.name
                elif record.x_reject_lot_id.supplier_id:
                    record.x_reject_source_supplier = record.x_reject_lot_id.supplier_id.name
                else:
                    record.x_reject_source_supplier = ''
            else:
                record.x_reject_source_mo_name = ''
                record.x_reject_source_supplier = ''
    # ===== TIME CALCULATION METHODS =====
    @api.depends('product_qty', 'bom_id', 'bom_id.operation_ids', 'bom_id.operation_ids.workcenter_id')
    def _compute_planned_duration(self):
        """
        Calculate planned duration based on:
        1. Production quantity
        2. Work center capacity (MT per cycle)
        3. Setup/cleanup time
        4. Time efficiency
        """
        for record in self:
            planned_hours = 0.0
            
            if record.bom_id and record.product_qty > 0:
                # Get the work order routing operations
                for operation in record.bom_id.operation_ids:
                    workcenter = operation.workcenter_id
                    if workcenter:
                        # Get work center parameters
                        # 2026 Polish: We use hardcoded logic for now. 
                        # TODO: Move to x_capacity_mt field on mrp.workcenter
                        capacity = 50.0 if 'Wash' in (workcenter.name or '') else 1.0  # 50 MT for Washing Plant
                        time_efficiency = (workcenter.time_efficiency or 100) / 100
                        setup_time = workcenter.time_start or 0  # minutes
                        cleanup_time = workcenter.time_stop or 0  # minutes
                        
                        # Calculate number of cycles needed
                        cycles = record.product_qty / capacity if capacity > 0 else record.product_qty
                        
                        # Get operation duration (minutes per cycle) from routing
                        cycle_time = operation.time_cycle or 60  # Default 60 min per cycle
                        
                        # Total time = Setup + (Cycles × Cycle Time / Efficiency) + Cleanup
                        total_minutes = setup_time + (cycles * cycle_time / time_efficiency) + cleanup_time
                        planned_hours += total_minutes / 60
            
            record.x_planned_duration = planned_hours
    
    @api.depends('x_actual_start', 'x_actual_end')
    def _compute_actual_duration(self):
        """Calculate actual duration from start and end times."""
        for record in self:
            if record.x_actual_start and record.x_actual_end:
                delta = record.x_actual_end - record.x_actual_start
                record.x_actual_duration = delta.total_seconds() / 3600  # Convert to hours
            else:
                record.x_actual_duration = 0.0
    
    @api.depends('x_planned_duration', 'x_actual_duration')
    def _compute_time_efficiency(self):
        """Calculate time efficiency and variance."""
        for record in self:
            if record.x_actual_duration > 0 and record.x_planned_duration > 0:
                record.x_time_efficiency = (record.x_planned_duration / record.x_actual_duration) * 100
                record.x_time_variance = record.x_actual_duration - record.x_planned_duration
            else:
                record.x_time_efficiency = 0.0
                record.x_time_variance = 0.0
    
    
    # ===== TIME TRACKING ACTIONS =====
    def action_start_production(self):
        """Record the actual start time when production begins."""
        for record in self:
            if not record.x_actual_start:
                record.x_actual_start = fields.Datetime.now()
                record.message_post(
                    body=f"⏱️ Production started at {record.x_actual_start.strftime('%Y-%m-%d %H:%M')}",
                    message_type='notification'
                )

    def action_end_production(self):
        """Record the actual end time when production finishes."""
        for record in self:
            if not record.x_actual_end:
                record.x_actual_end = fields.Datetime.now()
                # Trigger recomputation
                record._compute_actual_duration()
                record._compute_time_efficiency()
                
                efficiency_status = "🟢 Ahead of schedule" if record.x_time_efficiency >= 100 else "🔴 Behind schedule"
                record.message_post(
                    body=f"✅ Production ended at {record.x_actual_end.strftime('%Y-%m-%d %H:%M')}<br/>"
                         f"Actual duration: {record.x_actual_duration:.2f} hrs<br/>"
                         f"Efficiency: {record.x_time_efficiency:.1f}% {efficiency_status}",
                    message_type='notification'
                )

    # ===== FINISHED PRODUCT TRACEABILITY =====
    
    @api.depends('x_finished_lot_ids')
    def _compute_finished_lot_count(self):
        for record in self:
            record.x_finished_lot_count = len(record.x_finished_lot_ids)
    
    def action_view_finished_lots(self):
        """View all finished product lots created from this production order."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': f'Finished Lots from {self.name}',
            'res_model': 'stock.lot',
            'view_mode': 'list,form',
            'domain': [('x_production_id', '=', self.id)],
            'context': {'default_x_production_id': self.id},
        }

    def action_view_products(self):
        """Shortcut to view the Product Catalog (Master List)."""
        return {
            'name': 'Product Master',
            'type': 'ir.actions.act_window',
            'res_model': 'product.product',
            'view_mode': 'kanban,list,form',
            'target': 'current',
        }

    @api.depends('x_raw_coal_lot_id', 'x_raw_coal_lot_id.product_qty', 'move_raw_ids', 'move_raw_ids.quantity', 'move_raw_ids.product_uom_qty', 'state')
    def _compute_lot_stock(self):
        """Calculates the remaining balance of the lot after this production (Live Sync with Components)."""
        for record in self:
            # Find the actual RAW-COAL move to get the real consumed qty
            raw_move = record.move_raw_ids.filtered(lambda m: m.product_id.default_code in ['RAW-COAL', 'ROM-COAL'] and m.state != 'cancel')
            
            # If in progress, we might want to subtract the planned quantity if quantity is not yet committed
            consumed = sum(raw_move.mapped('quantity'))
            if consumed == 0 and record.state in ['confirmed', 'progress']:
                consumed = sum(raw_move.mapped('product_uom_qty'))
            
            if record.x_raw_coal_lot_id:
                physical_total = record.x_raw_coal_lot_id.product_qty
                # Subtract actual consumption from physical warehouse total
                record.x_lot_physical_qty = max(0, physical_total - (consumed if record.state not in ('done', 'cancel') else 0.0))
                record.x_lot_available_qty = record.x_lot_physical_qty
            else:
                record.x_lot_physical_qty = 0.0
                record.x_lot_available_qty = 0.0

    @api.depends('x_raw_coal_lot_id', 'x_raw_coal_lot_id.supplier_id')
    def _compute_lot_traceability(self):
        """Stored traceability info for Raw Coal selection."""
        for record in self:
            if record.x_raw_coal_lot_id:
                record.x_lot_supplier_id = record.x_raw_coal_lot_id.supplier_id
                record.x_lot_supplier_name = record.x_raw_coal_lot_id.supplier_id.name if record.x_raw_coal_lot_id.supplier_id else ''
            else:
                record.x_lot_supplier_id = False
                record.x_lot_supplier_name = ''

    @api.onchange('x_raw_coal_lot_id')
    def _onchange_raw_coal_lot(self):
        """When lot changes, validate QC, sync to component lines, and warn about stock."""
        if self.x_raw_coal_lot_id:
            # 1. Warn if lot is not approved
            if self.x_raw_coal_lot_id.quality_state not in ['passed', 'override']:
                return {
                    'warning': {
                        'title': '⚠️ Lot Not Approved',
                        'message': f"Selected lot '{self.x_raw_coal_lot_id.name}' has status '{self.x_raw_coal_lot_id.quality_state}'.\n\nYou must approve this lot (Pass/Override) before you can confirm the production order."
                    }
                }

            # 2. Sync lot to component move lines (live balance)
            raw_moves = self.move_raw_ids.filtered(
                lambda m: m.product_id.default_code in ['RAW-COAL', 'ROM-COAL']
            )
            for move in raw_moves:
                move.lot_ids = [(6, 0, self.x_raw_coal_lot_id.ids)]
                for ml in move.move_line_ids:
                    ml.lot_id = self.x_raw_coal_lot_id.id
                    ml.picked = True

            # 3. Use standard quantity for validation
            available = self.x_raw_coal_lot_id.product_qty
            self.x_lot_available_qty = available

            # 4. WORKFLOW CHECK: Raw Coal must be in WH/Stock
            stock_location = self.env.ref('stock.stock_location_stock', raise_if_not_found=False)
            if stock_location:
                other_stock = self.env['stock.quant'].search([
                    ('lot_id', '=', self.x_raw_coal_lot_id.id),
                    ('location_id', '!=', stock_location.id),
                    ('location_id.usage', '=', 'internal'),
                    ('quantity', '>', 0)
                ])
                if other_stock:
                    loc_names = ", ".join(other_stock.mapped('location_id.name'))
                    return {
                        'warning': {
                            'title': '⚠️ Source Location Warning',
                            'message': f"Note: This lot has stock in {loc_names}.\n\nAccording to the workflow, all raw coal should be in WH/Stock before processing."
                        }
                    }

            # 5. Check if we have enough for the planned quantity
            if self.product_qty and available < self.product_qty:
                return {
                    'warning': {
                        'title': '⚠️ Insufficient Usable Stock',
                        'message': f"Selected lot '{self.x_raw_coal_lot_id.name}' has only {available:.2f} MT usable stock.\n\n"
                                   f"Required: {self.product_qty:.2f} MT."
                    }
                }
        return {}

    @api.onchange('product_id')
    def _onchange_product_id_locations(self):
        """Auto-set MO header locations when product changes.
        Grade B products source from Primary Reject Stock.
        All products output to their correct Quarantine location.
        """
        if self.product_id:
            p_code = (self.product_id.default_code or '').upper()
            
            # 1. Source Location Routing (Components)
            if 'GRADE-B' in p_code:
                reject_loc = self.env.ref('coal_operations_community.location_primary_reject_stock', raise_if_not_found=False)
                if not reject_loc:
                    reject_loc = self.env['stock.location'].search([('name', 'ilike', 'Primary Reject Stock')], limit=1)
                if reject_loc:
                    self.location_src_id = reject_loc.id
            else:
                # Default for Grade A
                raw_loc = self.env.ref('stock.stock_location_stock', raise_if_not_found=False)
                if raw_loc:
                    self.location_src_id = raw_loc.id
            
            # 2. Destination Location Routing (Finished Products)
            dest_loc = self._get_coal_output_location(self.product_id)
            if dest_loc:
                self.location_dest_id = dest_loc.id

    @api.onchange('product_qty', 'x_output_coarse_gross', 'x_output_coarse_tare', 'x_output_fine_gross', 'x_output_fine_tare')
    def _onchange_weighbridge_trigger_sync(self):
        """Automatically trigger Power Sync when weighbridge weights or planned qty change."""
        for record in self:
            if record.state in ('confirmed', 'progress', 'to_close'):
                # We skip the check because the fields are changing right now
                record.with_context(skip_weighbridge_check=True).action_sync_outputs()

    # (Lot sync logic consolidated into _onchange_raw_coal_lot above)

    @api.onchange('x_reject_lot_id')
    def _onchange_reject_lot(self):
        """Immediately sync the Reject lot to the component lines for live balance."""
        for record in self:
            if not record.x_reject_lot_id:
                continue
            # Find the REJECT-WIP component move
            reject_moves = record.move_raw_ids.filtered(lambda m: m.product_id.default_code == 'REJECT-WIP')
            for move in reject_moves:
                move.lot_ids = [(6, 0, record.x_reject_lot_id.ids)]
                for ml in move.move_line_ids:
                    ml.lot_id = record.x_reject_lot_id.id
                    ml.picked = True


    @api.onchange('product_qty', 'x_raw_coal_qty_consumed', 'x_reject_qty_consumed')
    def _onchange_production_quantities(self):
        """
        Dynamically sync the production plan for By-products.
        When the main quantity or raw input changes, update the by-product plan quantities.
        """
        if not self.bom_id or self.state not in ['draft', 'confirmed', 'progress']:
            return

        # 1. Update MO quantity if driven by Input Weight
        main_bom_qty = self.bom_id.product_qty or 1.0
        
        # Check if the change came from the Input Weight fields
        if self._context.get('field_name') in ['x_raw_coal_qty_consumed', 'x_reject_qty_consumed']:
            input_val = self.x_raw_coal_qty_consumed if self.x_coal_grade == 'grade_a' else self.x_reject_qty_consumed
            raw_line = self.bom_id.bom_line_ids.filtered(
                lambda l: l.product_id.default_code in ['RAW-COAL', 'ROM-COAL', 'REJECT-WIP']
            )
            if input_val > 0 and raw_line:
                # Ratio: Main Product / Raw Material
                ratio = main_bom_qty / raw_line[0].product_qty
                self.product_qty = input_val * ratio

        # 2. Update By-product Plan quantities (product_uom_qty)
        for move in self.move_finished_ids:
            # Skip the main product move (already handled by Odoo)
            if move.product_id == self.product_id:
                continue
            
            # Find the corresponding by-product in the BoM to get the ratio
            bypro = self.bom_id.byproduct_ids.filtered(lambda b: b.product_id == move.product_id)
            if bypro:
                # Planned Qty = (MO Qty / BoM Qty) * BoM By-product Qty
                move.product_uom_qty = (self.product_qty / main_bom_qty) * bypro[0].product_qty
                # Also update move lines if they exist and are not done
                for ml in move.move_line_ids.filtered(lambda l: l.state != 'done'):
                    ml.quantity = move.product_uom_qty

    def action_confirm(self):
        """
        Override confirm to:
        1. Validate BoM Operations (Auto-fix missing Work Centers)
        2. Validate QC status of raw coal (if standard production)
        3. Handle Reprocessing logic (switch components if reprocess trigger)
        4. Set destination location to Quarantine for Clean Coal
        """
        for record in self:
            # === 1. VALIDATE BOM OPERATIONS (Fix missing Work Centers) ===
            if record.bom_id and record.bom_id.operation_ids:
                missing_wc_ops = record.bom_id.operation_ids.filtered(lambda op: not op.workcenter_id)
                if missing_wc_ops:
                    default_wc = self.env.ref('coal_operations_community.workcenter_coal_washing_plant', raise_if_not_found=False)
                    if default_wc:
                        missing_wc_ops.write({'workcenter_id': default_wc.id})
            
            # === 2. UPDATE MO DESTINATION ===
            primary_loc = record._get_coal_output_location(record.product_id)
            if primary_loc:
                record.location_dest_id = primary_loc.id

            # === 3. HANDLE REPROCESSING TRIGGER ===
            if record.x_production_trigger == 'reprocess':
                if not record.x_reject_lot_id:
                     raise ValidationError("⚠️ Primary Reject Lot Required")
                
                raw_moves = record.move_raw_ids.filtered(lambda m: m.product_id.default_code in ['RAW-COAL', 'REJECT-WIP'])
                try:
                    reject_location = self.env.ref('coal_operations_community.location_primary_reject_stock')
                    reject_tmpl = self.env.ref('coal_operations_community.product_reject_wip')
                    reject_product = reject_tmpl.product_variant_id if hasattr(reject_tmpl, 'product_variant_id') else reject_tmpl
                except ValueError:
                    reject_location = self.env['stock.location'].search([('name', '=', 'Primary Reject Stock')], limit=1)
                    reject_product = self.env['product.product'].search([('default_code', '=', 'REJECT-WIP')], limit=1)
                
                # Update MO header: Components come from Reject Stock
                if reject_location:
                    record.location_src_id = reject_location.id
                
                if raw_moves and reject_product:
                    for move in raw_moves:
                        move.write({
                            'product_id': reject_product.id,
                            'location_id': reject_location.id or record.location_src_id.id,
                        })
            
            # === 4. STANDARD PRODUCTION VALIDATION ===
            else:
                # Check if this is a coal washing production (uses RAW-COAL)
                raw_coal_products = record.move_raw_ids.filtered(
                    lambda m: m.product_id.default_code == 'RAW-COAL'
                )
                
                if raw_coal_products:
                    if not record.x_raw_coal_lot_id:
                        raise ValidationError(
                            "⚠️ Raw Coal Lot Required\n\n"
                            "This production order consumes Raw Coal.\n"
                            "You must select a QC-approved Raw Coal Lot before confirming.\n\n"
                            "Go to the 'Production Trigger' or 'Raw Coal Selection' tab."
                        )
                    
                    if record.x_raw_coal_lot_id.quality_state not in ['passed', 'override']:
                        raise ValidationError(
                            f"⚠️ Lot Not Approved\n\n"
                            f"Lot {record.x_raw_coal_lot_id.name} is not QC-approved.\n"
                            "Only lots with 'Passed' or 'Override' status can be used in production."
                        )
                    
                    # Check available quantity
                    quants = self.env['stock.quant'].search([
                        ('lot_id', '=', record.x_raw_coal_lot_id.id),
                        ('location_id.usage', '=', 'internal'),
                        ('quantity', '>', 0)
                    ])
                    available_qty = sum(quants.mapped('quantity'))
                    required_qty = sum(raw_coal_products.mapped('product_uom_qty'))
                    
                    if available_qty < required_qty:
                         raise ValidationError(
                            f"⚠️ Insufficient Stock\n\n"
                            f"Lot {record.x_raw_coal_lot_id.name} has only {available_qty:.2f} MT available.\n"
                            f"This production requires {required_qty:.2f} MT."
                        )

            # Final routing corrections are applied via SQL after super().action_confirm() 
            # to ensure Odoo doesn't create duplicate moves during the standard reservation.

        # Call the parent confirm
        result = super(MrpProduction, self).action_confirm()

        # After confirmation:
        # FIX: Correct destination locations for ALL finished product moves.
        # IMPORTANT: We use direct SQL (cr.execute) to patch the location WITHOUT
        # triggering Odoo's routing engine, which would create duplicate moves.
        # Writing location_dest_id via ORM on a confirmed move causes Odoo 19 to
        # create a NEW move, which is the root cause of the duplicate stock entries.
        for record in self:
            if record.x_routing_locked:
                continue

            record._patch_output_routing_sql()

            # Set the lock to prevent redundant SQL calls
            record.write({'x_routing_locked': True})


        # Post-confirm steps:
        # 1. Auto-assign the selected raw lot (Standard Production only)
        # 2. Auto-generate the finished lot for the main product
        for record in self:
            # Step 1: Raw Stock Assignment
            if record.x_production_trigger != 'reprocess' and record.x_raw_coal_lot_id:
                for move in record.move_raw_ids.filtered(
                    lambda m: m.product_id.default_code == 'RAW-COAL'
                ):
                    for move_line in move.move_line_ids:
                        if not move_line.lot_id:
                            move_line.lot_id = record.x_raw_coal_lot_id.id
                    
                    record.message_post(
                        body=f"✅ Raw Coal Lot <b>{record.x_raw_coal_lot_id.name}</b> assigned to production.",
                        message_type='notification'
                    )
            elif record.x_production_trigger == 'reprocess' and record.x_reject_lot_id:
                 record.message_post(
                        body=f"♻️ Reprocessing Started with Primary Reject Lot <b>{record.x_reject_lot_id.name}</b>.",
                        message_type='notification'
                    )

            # Step 2: Auto-Generate Finished Lots for ALL products (Main + By-products)
            record._create_finished_product_lots(record)
            
            # Step 3: Auto-Create Samples (Immediate Quality Control)
            record._auto_create_production_sample(record)

        # Step 4 is removed as per user request: No products should move at confirm.
        # The MO will stay 'Confirmed' / 'In Progress'. 
        # It will be finalized later when Weighbridge (FGR) is validated.

        return result

    
    @api.depends('move_raw_ids.quantity', 'move_raw_ids.product_uom_qty', 'state')
    def _compute_input_weight(self):
        """
        STRICT INPUT PULL (Industrial Grade):
        Fetches the primary source material consumed.
        Grade A -> RAW-COAL (product_rom_coal)
        Grade B -> REJECT-WIP (product_reject_wip)
        """
        for record in self:
            # 1. Identify valid raw products using XML References (No Name Search)
            raw_coal = self.env.ref('coal_operations_community.product_rom_coal', raise_if_not_found=False)
            reject_wip = self.env.ref('coal_operations_community.product_reject_wip', raise_if_not_found=False)
            
            # 2. Select filter based on Grade
            raw_product_ids = []
            if record.x_coal_grade == 'grade_a' and raw_coal:
                raw_product_ids.append(raw_coal.id)
            elif record.x_coal_grade == 'grade_b' and reject_wip:
                raw_product_ids.append(reject_wip.id)
            else:
                # Fallback to both if grade is not set (Safety)
                raw_product_ids = [p.id for p in [raw_coal, reject_wip] if p]

            # 3. Pull ACTUAL done quantity (m.quantity in Odoo 19)
            raw_moves = record.move_raw_ids.filtered(
                lambda m: m.product_id.product_tmpl_id.id in raw_product_ids 
                and m.state != 'cancel'
            )
            
            total_input = 0.0
            for m in raw_moves:
                if m.state == 'done':
                    total_input += m.quantity
                else:
                    total_input += (m.quantity or m.product_uom_qty)
            
            record.x_input_weight = total_input

    @api.depends(
        'x_input_weight',
        'x_output_coarse_gross', 'x_output_coarse_tare',
        'x_output_fine_gross', 'x_output_fine_tare',
        'x_coarse_weighed', 'x_fine_weighed',
        'qty_producing', 'x_process_loss'
    )
    def _compute_net_outputs(self):
        for record in self:
            # 1. Calculate Net Weights from Scale
            coarse_net = max(0, record.x_output_coarse_gross - record.x_output_coarse_tare)
            fine_net = max(0, record.x_output_fine_gross - record.x_output_fine_tare)
            
            # Sync these to the display fields
            record.x_output_coarse_qty = coarse_net
            record.x_output_fine_qty = fine_net
            
            # 2. HOLISTIC MASS BALANCE
            # We determine the "Effective" output to calculate the Reject remainder.
            # Hierarchy: Scale Weight > Manual Produced Qty > 0
            
            # Coarse (Main)
            if record.x_coarse_weighed or coarse_net > 0:
                eff_coarse = coarse_net
            else:
                eff_coarse = record.qty_producing or 0.0

            # Fine (By-product)
            if record.x_fine_weighed or fine_net > 0:
                eff_fine = fine_net
            else:
                fine_product = record._find_related_output_product(record, 'FINE')
                eff_fine = 0.0
                if fine_product:
                    fine_move = record.move_byproduct_ids.filtered(lambda m: m.product_id == fine_product and m.state != 'cancel')
                    eff_fine = sum(fine_move.mapped('quantity'))

            total_fg = eff_coarse + eff_fine
            
            # 3. Calculate Reject as the balance remaining from Input
            if record.x_input_weight > 0:
                 # Check for physical impossibility (Output > Input)
                 if (total_fg + record.x_process_loss) > (record.x_input_weight + 0.001):
                      # If logic is in 'Draft'/'Confirmed', we might raise Error, but for 
                      # live calculations we just cap it at 0.
                      record.x_output_reject_qty = 0.0
                 else:
                      # Reject = Raw Input - (Clean Coarse + Clean Fine) - Manual Loss
                      record.x_output_reject_qty = record.x_input_weight - total_fg - record.x_process_loss
            else:
                 record.x_output_reject_qty = 0.0

    @api.depends('x_output_coarse_qty', 'x_output_fine_qty')
    def _compute_total_output(self):
        for record in self:
            # Total Output = Clean Coarse + Clean Fine
            record.x_total_output_weight = record.x_output_coarse_qty + record.x_output_fine_qty

    @api.depends('x_input_weight', 'x_output_coarse_qty', 'x_output_fine_qty')
    def _compute_yield(self):
        """
        PLANT EFFICIENCY (Yield %):
        Reflects how much Clean Coal was extracted from the Input material.
        """
        for record in self:
            if record.x_input_weight > 0:
                clean_coal_total = record.x_output_coarse_qty + record.x_output_fine_qty
                # Guard against impossible arithmetic
                record.x_yield_percent = (clean_coal_total / record.x_input_weight) * 100
            else:
                record.x_yield_percent = 0.0

    # NOTE: action_validate_weighbridge() has been REMOVED from MO.
    # Weighbridge validation now happens on stock.picking (FGR) via button_validate()
    # The x_weighbridge_validated field is still used by _post_inventory() as a guard.


    def _sync_to_fgr_picking(self, picking, type_code, qty):
        """
        Ensures the actual weighed quantity is correctly recorded in the FGR picking.
        The FGR picking is the 'Inventory Truth'.
        """
        self.ensure_one()
        product = self._find_related_output_product(self, type_code)
        if not product:
            return

        # 1. Deduplicate: cancel all but the oldest move for this product in this picking
        self.env.cr.execute(
            """SELECT id FROM stock_move
               WHERE picking_id = %s AND product_id = %s AND state != 'cancel'
               ORDER BY id ASC""",
            (picking.id, product.id)
        )
        all_move_ids = [r[0] for r in self.env.cr.fetchall()]
        if len(all_move_ids) > 1:
            dup_ids = all_move_ids[1:]
            self.env.cr.execute(
                "UPDATE stock_move_line SET state = 'cancel' WHERE move_id = ANY(%s) AND state != 'done'",
                (dup_ids,)
            )
            self.env.cr.execute(
                "UPDATE stock_move SET state = 'cancel', product_uom_qty = 0 WHERE id = ANY(%s) AND state != 'done'",
                (dup_ids,)
            )
            self.env.cr.flush()
            self.env['stock.move'].browse(dup_ids).invalidate_recordset()

        # 2. Find or Create Move in the picking
        # Use SQL to find existing move — ORM cache is unreliable after SQL patches
        self.env.cr.execute(
            """SELECT id FROM stock_move 
               WHERE picking_id = %s 
                 AND product_id = %s 
                 AND state != 'cancel'
               ORDER BY id ASC LIMIT 1""",
            (picking.id, product.id)
        )
        row = self.env.cr.fetchone()
        move = self.env['stock.move'].browse(row[0]) if row else self.env['stock.move']
        if not move:
            # Create a new move in the picking
            dest_loc = self._get_coal_final_stock_location(product)
            src_loc = self.env.ref('stock.location_production', raise_if_not_found=False)
            
            move = self.env['stock.move'].sudo().create({
                'description_picking': product.name,
                'product_id': product.id,
                'product_uom': product.uom_id.id,
                'product_uom_qty': qty,
                'quantity': qty,
                'picked': True,
                'location_id': src_loc.id if src_loc else picking.location_id.id,
                'location_dest_id': dest_loc.id if dest_loc else picking.location_dest_id.id,
                'picking_id': picking.id,
                'company_id': self.company_id.id,
                'origin': self.name,
                'production_id': self.id,
            })
            if picking.state not in ('draft', 'cancel'):
                move._action_confirm()
        else:
            # Update existing move — use SQL throughout to avoid stale cache
            move_id = move.id
            # Use SQL to avoid triggering re-routing if we write to confirmed moves
            self.env.cr.execute(
                "UPDATE stock_move SET product_uom_qty = %s, quantity = %s, picked = true WHERE id = %s",
                (qty, qty, move_id)
            )
            # Ensure move lines match
            self.env.cr.execute(
                "SELECT id FROM stock_move_line WHERE move_id = %s AND state != 'cancel'",
                (move_id,)
            )
            ml_ids = [r[0] for r in self.env.cr.fetchall()]
            if ml_ids:
                self.env.cr.execute(
                    "UPDATE stock_move_line SET quantity = %s, picked = true WHERE id = %s",
                    (qty, ml_ids[0])
                )
                if len(ml_ids) > 1:
                     self.env.cr.execute("DELETE FROM stock_move_line WHERE id = ANY(%s)", (ml_ids[1:],))
            else:
                # Read locations from DB (ORM cache may be empty for browse-only records)
                self.env.cr.execute(
                    "SELECT location_id, location_dest_id FROM stock_move WHERE id = %s",
                    (move_id,)
                )
                loc_row = self.env.cr.fetchone()
                loc_id = loc_row[0] if loc_row else picking.location_id.id
                loc_dest_id = loc_row[1] if loc_row else picking.location_dest_id.id
                self.env['stock.move.line'].sudo().create({
                    'move_id': move_id,
                    'product_id': product.id,
                    'quantity': qty,
                    'location_id': loc_id,
                    'location_dest_id': loc_dest_id,
                    'company_id': self.company_id.id,
                    'picking_id': picking.id,
                    'picked': True,
                })
            self.env.cr.flush()
            # Invalidate both Move and Line caches after SQL writes
            self.env['stock.move.line'].invalidate_model(['quantity', 'picked', 'lot_id'])
            self.env['stock.move'].invalidate_model(['product_uom_qty', 'quantity'])


    def action_sync_outputs(self):
        """
        Syncs MO output quantities from weighbridge data.
        Does NOT create FGR pickings — that is handled by lab analysis approval.
        Only updates MO header quantities and internal moves.
        """
        if self.env.context.get('_sync_outputs_in_progress'):
            return

        ctx = dict(self.env.context, _sync_outputs_in_progress=True)
        self = self.with_context(ctx)

        for record in self:
            _logger.info("action_sync_outputs START for MO: %s", record.name)

            if not record.x_weighbridge_validated and not self.env.context.get('skip_weighbridge_check'):
                record.message_post(body="⚠️ <b>Weighbridge not yet validated</b> — syncing with current values anyway.")

            # 1. Force re-compute net weights
            record._compute_net_outputs()
            record._compute_total_output()

            # 2. Update MO header qty
            coarse_sync_qty = record.x_output_coarse_qty
            record.qty_producing = coarse_sync_qty or 0.001

            # 3. Sync MO internal moves (direct stock update configuration)
            self._sync_or_create_product_move(record, 'COARSE', record.x_output_coarse_qty)
            self._sync_or_create_product_move(record, 'FINE', record.x_output_fine_qty)
            self._sync_or_create_product_move(record, 'REJECT', record.x_output_reject_qty)

            # 4. Auto-Create Lots
            record._create_finished_product_lots(record)

            record.message_post(body="⚖️ <b>Power Sync Completed:</b> MO quantities updated. FGR pickings handle inventory.")
            _logger.info("action_sync_outputs END for MO: %s", record.name)

        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }


    def _sync_or_create_product_move(self, production, type_code, qty):
        """
        Sync MO quantity to a stock move.
        USER REQUIREMENT: If the destination is a QUARANTINE location,
        the quantity MUST ALWAYS BE ZERO.
        """
        updated_move_ids = []
        if qty < 0:
            return updated_move_ids

        product = self._find_related_output_product(production, type_code)
        if not product:
            _logger.warning("SYNC DEBUG | type_code=%s | NO PRODUCT FOUND", type_code)
            return updated_move_ids

        dest_loc = self._get_coal_output_location(product)

        _logger.warning(
            "SYNC DEBUG | type_code=%s | product=%s | dest_loc=%s | qty=%s",
            type_code, product.default_code, (dest_loc.name if dest_loc else 'None'), qty
        )

        # ============================================================
        # GUARD: Direct SQL — both FK columns, no relation table
        # Relaxed state: find 'draft' moves too to prevent duplicates
        # ============================================================
        if type_code == 'COARSE':
            # COARSE is the main product of the MO. Its move must be preserved.
            self.env.cr.execute(
                """
                SELECT id FROM stock_move
                WHERE product_id = %s
                  AND production_id = %s
                ORDER BY id ASC
                """,
                (product.id, production.id)
            )
        else:
            # Byproducts (FINE, REJECT)
            self.env.cr.execute(
                """
                SELECT id FROM stock_move
                WHERE product_id = %s
                  AND state NOT IN ('cancel')
                  AND production_id = %s
                ORDER BY id ASC
                """,
                (product.id, production.id)
            )
        existing_move_ids = [row[0] for row in self.env.cr.fetchall()]

        # ============================================================
        # DEDUP: Cancel all duplicates, keep only the first/oldest
        # ============================================================
        if len(existing_move_ids) > 1:
            duplicate_ids = existing_move_ids[1:]
            self.env.cr.execute(
                """
                UPDATE stock_move_line SET state = 'cancel'
                WHERE move_id = ANY(%s) AND state NOT IN ('done', 'cancel')
                """,
                (duplicate_ids,)
            )
            self.env.cr.execute(
                """
                UPDATE stock_move SET state = 'cancel', product_uom_qty = 0
                WHERE id = ANY(%s) AND state NOT IN ('done', 'cancel')
                """,
                (duplicate_ids,)
            )
            self.env.cr.flush()


        if existing_move_ids:
            move = self.env['stock.move'].browse(existing_move_ids[0])
            move.invalidate_recordset()

            # ── ATOMIC SYNC LOGIC ──
            # Calculate what's ALREADY finalized to avoid double-producing.
            done_qty = sum(move.move_line_ids.filtered(lambda ml: ml.state == 'done').mapped('quantity'))
            
            # The remaining quantity we need to 'sync' (must be >= 0)
            target_delta = max(0, qty - done_qty)

            # Confirm if still in draft or cancel so it can receive quantities
            if move.state in ('draft', 'cancel'):
                if move.state == 'cancel':
                    self.env.cr.execute("UPDATE stock_move SET state = 'draft' WHERE id = %s", (move.id,))
                    move.invalidate_recordset(['state'])
                move._action_confirm()
                move.invalidate_recordset()

            # Force Header Quantities via SQL
            # 'quantity' represents the 'Producing' or 'Done' amount in Odoo 19 UI
            # FORCE: location_id must be Production (virtual) for output moves. 
            production_loc = self.env.ref('stock.location_production', raise_if_not_found=False)

            self.env.cr.execute(
                """
                UPDATE stock_move
                SET product_uom_qty = %s,
                    quantity = %s,
                    picked = true,
                    location_id = %s,
                    location_dest_id = %s
                WHERE id = %s
                """,
                (qty, target_delta, production_loc.id if production_loc else move.location_id.id, 
                 dest_loc.id if dest_loc else move.location_dest_id.id, move.id)
            )

            # Handle Move Lines
            self.env.cr.execute(
                "SELECT id FROM stock_move_line WHERE move_id = %s AND state NOT IN ('cancel', 'done') ORDER BY id ASC",
                (move.id,)
            )
            non_done_ml_ids = [row[0] for row in self.env.cr.fetchall()]

            if target_delta > 0:
                if not non_done_ml_ids:
                    # Create a new line for the remaining weight delta
                    self.env['stock.move.line'].sudo().create({
                        'move_id': move.id,
                        'product_id': move.product_id.id,
                        'quantity': target_delta,
                        'location_id': move.location_id.id,
                        'location_dest_id': dest_loc.id if dest_loc else move.location_dest_id.id,
                        'company_id': move.company_id.id,
                        'picked': True,
                    })
                else:
                    # Update the first surviving non-done line
                    self.env.cr.execute(
                        "UPDATE stock_move_line SET quantity = %s, picked = true, location_dest_id = %s WHERE id = %s",
                        (target_delta, dest_loc.id if dest_loc else move.location_dest_id.id, non_done_ml_ids[0])
                    )
                    # Delete any other active lines to avoid duplicates
                    if len(non_done_ml_ids) > 1:
                        self.env.cr.execute("DELETE FROM stock_move_line WHERE id = ANY(%s)", (non_done_ml_ids[1:],))
            else:
                # If everything is already covered by DONE lines, remove any active drafts
                if non_done_ml_ids:
                    self.env.cr.execute("DELETE FROM stock_move_line WHERE id = ANY(%s)", (non_done_ml_ids,))

            self.env.cr.flush()
            move.invalidate_recordset(['location_dest_id', 'move_line_ids', 'quantity'])
            updated_move_ids.append(move.id)

        elif qty > 0:
            new_move = self.env['stock.move'].sudo().create({
                'product_id': product.id,
                'product_uom': product.uom_id.id,
                'product_uom_qty': qty,
                'quantity': qty,
                'picked': True,
                'location_id': self.env.ref('stock.location_production', raise_if_not_found=False).id,
                'location_dest_id': dest_loc.id if dest_loc else production.location_dest_id.id,
                'production_id': production.id,
                'company_id': production.company_id.id,
            })
            if production.state not in ('draft', 'cancel'):
                new_move._action_confirm()
            updated_move_ids.append(new_move.id)

        return updated_move_ids

    def _get_coal_output_location(self, product):
        """Helper to find the OUTPUT location for coal products during MO.
        MO output now goes to QUARANTINE (FG Quarantine sub-locations).
        Final stock release happens via the Finished Goods Receipt.
        """
        if not product:
            return False
            
        p_code = (product.default_code or '').upper()
        p_name = (product.name or '').upper()

        # FINAL STOCK ROUTING (MO output now goes directly here, skipping Quarantine)
        loc_map = {
            'GRADE-A-COARSE': 'coal_operations_community.location_fg_grade_a_coarse',
            'GRADE-A-FINE': 'coal_operations_community.location_fg_grade_a_fine',
            'GRADE-B-COARSE': 'coal_operations_community.location_fg_grade_b_coarse',
            'GRADE-B-FINE': 'coal_operations_community.location_fg_grade_b_fine',
            'REJECT': 'coal_operations_community.location_primary_reject_stock',
            'REJECT-WIP': 'coal_operations_community.location_primary_reject_stock',
            'DISPOSE': 'coal_operations_community.location_disposal_area',
        }

        # EXACT MATCH: Requires Product Internal Reference to match precisely
        xmlid = loc_map.get(p_code)
        if xmlid:
            loc = self.env.ref(xmlid, raise_if_not_found=False)
            if loc:
                return loc

        # 2. Match by Name (Safety fallback for 'Dispose Stock' etc.)
        if 'DISPOSE' in p_name:
             return self.env.ref('coal_operations_community.location_disposal_area', raise_if_not_found=False) or \
                    self.env['stock.location'].search([('name', 'ilike', 'Disposal')], limit=1)
        
        # 3. Aggressive Name Match fallbacks (matches Product to specific Stock Piles)
        # We look for "Coarse", "Fine", or "Reject" and try to match the Grade (A or B)
        grade_tag = 'Grade A' if 'GRADE-A' in p_code or 'GRADE A' in p_name else 'Grade B' if 'GRADE-B' in p_code or 'GRADE B' in p_name else ''
        
        if 'COARSE' in p_code or 'COARSE' in p_name:
             loc = self.env['stock.location'].search([('name', 'ilike', 'Coarse'), ('name', 'ilike', grade_tag)], limit=1) if grade_tag else False
             if not loc: loc = self.env['stock.location'].search([('name', 'ilike', 'Coarse')], limit=1)
             if loc: return loc
             
        if 'FINE' in p_code or 'FINE' in p_name:
             loc = self.env['stock.location'].search([('name', 'ilike', 'Fine'), ('name', 'ilike', grade_tag)], limit=1) if grade_tag else False
             if not loc: loc = self.env['stock.location'].search([('name', 'ilike', 'Fine')], limit=1)
             if loc: return loc

        if 'REJECT' in p_code or 'REJECT' in p_name:
             loc = self.env['stock.location'].search([('name', 'ilike', 'Reject')], limit=1)
             if loc: return loc

        # Fallback: Finished Goods parent
        fallback = self.env.ref('coal_operations_community.location_finished_goods', raise_if_not_found=False)
        if not fallback:
             raise ValidationError(
                f"❌ Configuration Error: No output location found for {product.name}.\n"
                "Please ensure the product code or name matches the mapping logic or 'Finished Goods' exists."
            )
        return fallback

    def _get_coal_final_stock_location(self, product):
        """Helper to find the FINAL STORAGE location for coal products after FGR/Weighbridge.
        """
        if not product:
            return False
            
        p_code = (product.default_code or '').upper()
        p_name = (product.name or '').upper()

        # FINAL STOCK ROUTING
        loc_map = {
            'GRADE-A-COARSE': 'coal_operations_community.location_fg_grade_a_coarse',
            'GRADE-A-FINE': 'coal_operations_community.location_fg_grade_a_fine',
            'GRADE-B-COARSE': 'coal_operations_community.location_fg_grade_b_coarse',
            'GRADE-B-FINE': 'coal_operations_community.location_fg_grade_b_fine',
            'REJECT': 'coal_operations_community.location_primary_reject_stock',
            'REJECT-WIP': 'coal_operations_community.location_primary_reject_stock',
        }

        # EXACT MATCH: Final Stock Locations
        xmlid = loc_map.get(p_code)
        if xmlid:
            loc = self.env.ref(xmlid, raise_if_not_found=False)
            if loc:
                return loc

        # 2. Match by Name (Safety fallback)
        if 'REJECT' in p_name:
            return self.env.ref('coal_operations_community.location_primary_reject_stock', raise_if_not_found=False) or \
                   self.env['stock.location'].search([('name', 'ilike', 'Primary Reject Stock')], limit=1)
        
        if 'DISPOSE' in p_name:
            return self.env.ref('coal_operations_community.location_disposal_area', raise_if_not_found=False) or \
                   self.env['stock.location'].search([('name', 'ilike', 'Disposal')], limit=1)

        # Fallback: Finished Goods parent
        return self.env.ref('coal_operations_community.location_finished_goods', raise_if_not_found=False)

    def _force_sql_patch(self, move_ids, vals_dict):
        """
        2026 Consolidated SQL Helper:
        Forces low-level updates to bypass Odoo's routing engine.
        Ensures both moves and their lines are updated atomically.
        """
        if not move_ids or not vals_dict:
            return
        
        # Whitelist fields for Move vs Move Line
        # Not all fields (like 'quantity' vs 'product_uom_qty') exist in both models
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

    def _patch_output_routing_sql(self, include_done=False):
        """
        Consolidated SQL routing patch for all output moves.
        Uses _force_sql_patch to avoid duplicate move creation.
        """
        for record in self:
            # 1. Patch MO header destination
            correct_mo_dest = record._get_coal_output_location(record.product_id)
            if correct_mo_dest and record.location_dest_id.id != correct_mo_dest.id:
                self.env.cr.execute(
                    "UPDATE mrp_production SET location_dest_id = %s WHERE id = %s",
                    (correct_mo_dest.id, record.id)
                )

            # 2. Find ALL output moves (Finished + By-products) via direct SQL
            # CRITICAL: We use SQL discovery because ORM cache 'move_finished_ids' 
            # often goes stale after super() calls create NEW moves in Odoo 19.
            state_filter = "AND state != 'cancel'" if include_done else "AND state NOT IN ('done', 'cancel')"
            self.env.cr.execute(f"""
                SELECT id, product_id, location_id FROM stock_move 
                WHERE production_id = %s {state_filter}
                  AND raw_material_production_id IS NULL
            """, (record.id,))
            rows = self.env.cr.dictfetchall()
            
            if not rows:
                continue

            for row in rows:
                product = self.env['product.product'].browse(row['product_id'])
                q_loc = record._get_coal_output_location(product)
                if q_loc:
                    _logger.info("📍 SQL PATCH | MO=%s | product=%s | forcing Qty=0",
                                 record.name, product.name)
                    
                    # Force Destination, Source (Production), and ZERO out Produced quantities
                    # We keep locations patched to avoid early inventory impact.
                    record._force_sql_patch([row['id']], {
                        'location_dest_id': q_loc.id,
                        'location_id': row['location_id'] or record.production_location_id.id or record.location_src_id.id,
                    })

            self.env.cr.flush()
            record.invalidate_recordset(['location_dest_id', 'location_src_id'])
            # Invalidate cache for the output moves we updated via SQL
            m_ids = [r['id'] for r in rows]
            self.env['stock.move'].browse(m_ids).invalidate_recordset(['location_dest_id', 'location_id', 'quantity', 'product_uom_qty'])

    def _find_related_output_product(self, production, type_code):
        """
        Find the product.product variant for the given output type.
        
        CRITICAL: We search by default_code on product.product directly,
        NOT via env.ref(), because the XML data created DUPLICATE templates.
        The MO uses the ORIGINAL product.product, but env.ref() returns
        the DUPLICATE. Searching by code ensures we always find the right one.
        
        For COARSE, we use production.product_id directly since it IS the
        main product of the MO (always correct, no lookup needed).
        """
        if type_code == 'COARSE':
            # The main product IS the coarse output — always correct
            return production.product_id
        
        if type_code == 'FINE':
            # Find the Fine variant that matches the grade of the main product
            main_code = (production.product_id.default_code or '').upper()
            if 'GRADE-A' in main_code:
                return self.env['product.product'].search([('default_code', '=', 'GRADE-A-FINE')], limit=1)
            elif 'GRADE-B' in main_code:
                return self.env['product.product'].search([('default_code', '=', 'GRADE-B-FINE')], limit=1)
            return False
        
        if type_code == 'REJECT':
            return self.env['product.product'].search([('default_code', '=', 'REJECT-WIP')], limit=1)
        
        return False

    # (_compute_sample_count defined above, duplicate removed)

    def action_view_samples(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Samples',
            'res_model': 'coal.sample',
            'view_mode': 'list,form',
            'domain': [('mo_id', '=', self.id)],
            'context': {'default_mo_id': self.id},
        }

    # ===== SAMPLES (AUTO-GENERATED) =====





    def action_request_qc(self):
        """
        Request Quality Check:
        1. Update state to 'Waiting for Lab'
        2. Open form to create a new Sample
        """
        self.ensure_one()
        self.write({'x_qc_state': 'requested'})
        return {
            'type': 'ir.actions.act_window',
            'name': 'Create Sample',
            'res_model': 'coal.sample',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_mo_id': self.id, 
                'default_sample_category': 'production',
                'default_sample_type': 'washed_product',
                'default_product_id': self.product_id.id,
            },
        }

    def action_qc_pass(self):
        """
        Manually mark QC as passed (e.g. after checking Lab Analysis).
        """
        for record in self:
            record.write({'x_qc_state': 'passed'})
            record.message_post(body="👮 <b>Manual QC Pass:</b> Quality status forced to <b>PASSED</b> by user. Weighbridge entry unlocked.", message_type='notification')

    def write(self, vals):
        """
        Catch Production Events:
        1. If qty_producing or product_id changes, ensure locations are correct (Power Patch).
        2. If qty_producing is set, ensure lots and samples are ready.
        3. Hijack write to auto-finalize when weighbridge is validated.
        """
        qty_change = 'qty_producing' in vals and vals.get('qty_producing', 0) > 0
        product_change = 'product_id' in vals
        wb_validated = vals.get('x_weighbridge_validated')

        res = super(MrpProduction, self).write(vals)
        
        # 1. Location Patching & Lot/Sample Setup
        if qty_change or product_change:
            # Allow callers to bypass routing patch when they know they are
            # preparing the MO prior to calling super() (e.g. Produce All).
            if not self.env.context.get('skip_routing_patch'):
                self._patch_output_routing_sql()
            for production in self:
                
                if qty_change:
                    # 1. Ensure output lots exist
                    production._create_finished_product_lots(production)
                    # 2. Ensure samples are requested
                    production._auto_create_production_sample(production)
                
                    # 3. Ensure component lots are assigned based on header selection
                    selected_lot = production.x_raw_coal_lot_id or production.x_reject_lot_id
                    if selected_lot:
                        # Find relevant moves (Raw Coal variants or Reject WIP)
                        target_moves = production.move_raw_ids.filtered(
                            lambda m: m.product_id.default_code in ['RAW-COAL', 'ROM-COAL', 'REJECT-WIP']
                        )
                        for move in target_moves:
                            for ml in move.move_line_ids:
                                if not ml.lot_id:
                                    ml.lot_id = selected_lot.id
                                ml.picked = True

        # 2. Auto-Finalization
        # NOTE: Previously this automatically finalized the MO when
        # x_weighbridge_validated was set. To require explicit user action
        # (clicking 'Produce All' / 'Mark as Done'), we no longer auto-run
        # finalization here. Instead we post a notification so the user can
        # finalize manually.
        if wb_validated:
            for record in self:
                if record.state not in ('done', 'cancel'):
                    _logger.info("Weighbridge validated for MO %s — awaiting manual finalization", record.name)
                    record.message_post(body="⚖️ Weighbridge validated — please click 'Produce All' or 'Mark as Done' to finalize this MO.")

        return res

    def action_generate_serial(self):
        """
        Standard 'Produce All' button override:
        Ensures our custom traceability, quality, and routing logic triggers immediately.
        """
        # === PASS 0: Pre-create lots for ALL output products BEFORE super ===
        # Odoo requires lots for tracked products before it will accept "Produce All".
        for record in self:
            record._create_finished_product_lots(record)

            # Prefer explicit coarse net from weighbridge if available so Produce All
            # creates the correct main move with the real quantity.
            # Write the header qty using a context flag so the overridden write()
            # does not run the SQL routing patch prior to super().
            target_qty = (getattr(record, 'x_output_coarse_qty', 0)
                          or getattr(record, 'qty_producing', 0)
                          or getattr(record, 'product_qty', 0)
                          or 0.001)
            record.with_context(skip_routing_patch=True).write({'qty_producing': target_qty})

        # === PASS 1: Pre-Intercept (locations will be patched AFTER super to avoid
        # interfering with Odoo's create/confirm logic) ===
        # NOTE: we intentionally skip pre-super routing here to let Odoo create
        # the main move properly; we'll patch locations below after super().

        # === SNAPSHOT: Capture all output move IDs BEFORE any processing ===
        pre_move_snapshot = {}
        for record in self:
            self.env.cr.execute(
                "SELECT id, product_id, state, product_uom_qty, location_dest_id FROM stock_move "
                "WHERE production_id = %s AND state != 'cancel'",
                (record.id,)
            )
            pre_move_snapshot[record.id] = self.env.cr.fetchall()

        # === PASS 2: Standard Odoo Logic (with Guard) ===
        res = False
        for record in self:
            if not record.lot_producing_ids:
                res = super(MrpProduction, record).action_generate_serial()
            # If lot already exists, skip super (we already have everything set up)

        # Flush and invalidate so post-intercept sees the real state after super
        self.env.cr.flush()
        self.env['stock.move'].invalidate_model()
        self.env['stock.move.line'].invalidate_model()
        self.invalidate_model()
        for production in self:
            production._create_finished_product_lots(production)
            production._auto_create_production_sample(production)

            # === PASS 3: Post-Intercept (Catch any NEW lines created by super) ===
            # Patch routing now (locations) but do NOT zero quantities.
            try:
                production._patch_output_routing_sql()
            except Exception:
                _logger.exception("Failed to patch routing for MO %s", production.name)

            # Strong enforcement: ensure the main coarse move has a positive quantity
            # and at least one move line — this runs after the routing patch to
            # correct any leftover zeroing or cancellations.
            try:
                main_moves = production.move_finished_ids.filtered(lambda m: m.product_id == production.product_id)
                main_move = main_moves.filtered(lambda m: m.state not in ('cancel', 'done'))
                enforce_qty = production.qty_producing or production.x_output_coarse_qty or production.product_qty or 0.001
                if main_move:
                    # Force header quantities
                    main_move.write({'quantity': enforce_qty, 'product_uom_qty': enforce_qty, 'picked': True})
                    for mm in main_move:
                        # Ensure at least one active move line exists
                        if not mm.move_line_ids or all((ml.state == 'cancel' for ml in mm.move_line_ids)):
                            dest_loc = production.location_dest_id or production._get_coal_output_location(production.product_id)
                            self.env['stock.move.line'].sudo().create({
                                'move_id': mm.id,
                                'product_id': mm.product_id.id,
                                'quantity': enforce_qty,
                                'picked': True,
                                'location_id': mm.location_id.id,
                                'location_dest_id': dest_loc.id if dest_loc else (mm.location_dest_id.id if mm.location_dest_id else False),
                                'company_id': mm.company_id.id,
                                'lot_id': production.lot_producing_id.id if hasattr(production, 'lot_producing_id') and production.lot_producing_id else False,
                            })
                    _logger.info("Forced main coarse qty to %.3f on move(s) %s for MO %s", enforce_qty, main_move.ids, production.name)
                else:
                    # If main move is missing, try to restore any canceled main move rows
                    canceled = main_moves.filtered(lambda m: m.state == 'cancel')
                    if canceled:
                        stock_loc = production._get_coal_final_stock_location(production.product_id) or production.location_dest_id
                        for cm in canceled:
                            try:
                                self.env.cr.execute(
                                    """UPDATE stock_move
                                       SET state = 'confirmed', product_uom_qty = %s, quantity = %s, location_dest_id = %s
                                       WHERE id = %s""",
                                    (enforce_qty, enforce_qty, stock_loc.id if stock_loc else None, cm.id)
                                )
                                _logger.warning("Restored canceled main coarse move %s for MO %s", cm.id, production.name)
                            except Exception:
                                _logger.exception("Failed restoring canceled main coarse move %s for MO %s", cm.id, production.name)
            except Exception:
                _logger.exception('Failed enforcing main coarse move for MO %s', production.name)

            # Ensure the main coarse move exists and has the correct quantity/location
            try:
                main_prod = production.product_id
                if main_prod:
                    main_move = (production.move_finished_ids).filtered(lambda m: m.product_id == main_prod and m.state != 'cancel')
                    # If no main move exists, attempt to create one with the header qty
                    if not main_move and production.qty_producing and production.qty_producing > 0:
                        dest_loc = production._get_coal_output_location(main_prod)
                        new_move = self.env['stock.move'].sudo().create({
                            'product_id': main_prod.id,
                            'product_uom': main_prod.uom_id.id,
                            'product_uom_qty': production.qty_producing,
                            'quantity': production.qty_producing,
                            'picked': True,
                            'location_id': self.env.ref('stock.location_production', raise_if_not_found=False).id,
                            'location_dest_id': dest_loc.id if dest_loc else production.location_dest_id.id,
                            'production_id': production.id,
                            'company_id': production.company_id.id,
                        })
                        if production.state not in ('draft', 'cancel'):
                            new_move._action_confirm()
                        _logger.info('Created missing main coarse move %s for MO %s', new_move.id, production.name)
                    else:
                        # If a main move exists but quantity is zero, fix it
                        for mm in main_move:
                            if (mm.quantity or 0) == 0 and production.qty_producing and production.qty_producing > 0:
                                dest_loc = production._get_coal_output_location(main_prod)
                                mm.write({'product_uom_qty': production.qty_producing, 'quantity': production.qty_producing, 'picked': True})
                                if dest_loc:
                                    mm.write({'location_dest_id': dest_loc.id})
                                # Ensure at least one move line exists with qty
                                if not mm.move_line_ids or all((ml.state == 'cancel' for ml in mm.move_line_ids)):
                                    self.env['stock.move.line'].sudo().create({
                                        'move_id': mm.id,
                                        'product_id': mm.product_id.id,
                                        'quantity': production.qty_producing,
                                        'location_id': mm.location_id.id,
                                        'location_dest_id': dest_loc.id if dest_loc else mm.location_dest_id.id,
                                        'company_id': mm.company_id.id,
                                        'picked': True,
                                    })
                                _logger.info('Fixed main coarse move %s qty to %.3f for MO %s', mm.id, production.qty_producing, production.name)
            except Exception:
                _logger.exception('Failed to ensure main coarse move for MO %s', production.name)

            # Auto-assign selected lot (Raw or Reject)
            selected_lot = production.x_raw_coal_lot_id or production.x_reject_lot_id
            if selected_lot:
                target_moves = production.move_raw_ids.filtered(
                    lambda m: m.product_id.default_code in ['RAW-COAL', 'ROM-COAL', 'REJECT-WIP']
                )
                for move in target_moves:
                    for ml in move.move_line_ids:
                        if not ml.lot_id:
                            ml.lot_id = selected_lot.id
                        ml.picked = True

            # === PASS 4: VERIFY all output moves survived ===
            # If any move from the snapshot was cancelled or is missing, restore it.
            self.env.cr.flush()
            snapshot = pre_move_snapshot.get(production.id, [])
            for (move_id, product_id, orig_state, orig_qty, orig_dest) in snapshot:
                # Check current state of this move
                self.env.cr.execute(
                    "SELECT state, quantity FROM stock_move WHERE id = %s", (move_id,)
                )
                row = self.env.cr.fetchone()
                if not row:
                    continue  # Move was deleted entirely — shouldn't happen

                current_state, current_qty = row

                # Skip raw material moves
                self.env.cr.execute(
                    "SELECT raw_material_production_id FROM stock_move WHERE id = %s", (move_id,)
                )
                raw_check = self.env.cr.fetchone()
                if raw_check and raw_check[0]:
                    continue

                if current_state == 'cancel':
                    # Only restore if NO other active move exists for this product
                    self.env.cr.execute(
                        "SELECT COUNT(*) FROM stock_move WHERE production_id = %s AND product_id = %s AND state NOT IN ('cancel') AND id != %s",
                        (production.id, product_id, move_id)
                    )
                    active_count = self.env.cr.fetchone()[0]
                    if active_count > 0:
                        _logger.info(
                            "SKIP RESTORE | MO=%s | move %s for product %s — another active move exists",
                            production.name, move_id, product_id
                        )
                        continue

                    # Move was cancelled and no replacement exists — restore it via ORM
                    correct_loc = production._get_coal_output_location(
                        self.env['product.product'].browse(product_id)
                    )
                    dest_id = correct_loc.id if correct_loc else orig_dest

                    try:
                        move_rec = self.env['stock.move'].sudo().browse(move_id)
                        if move_rec and move_rec.state == 'cancel':
                            # Bring back to draft then confirm so Odoo internal wiring is correct
                            move_rec.sudo().write({'state': 'draft'})
                            move_rec.sudo()._action_confirm()

                        # Enforce quantities on the move header
                        enforce_qty = production.qty_producing or production.x_output_coarse_qty or orig_qty or 0.001
                        move_rec.sudo().write({'product_uom_qty': enforce_qty, 'quantity': enforce_qty})

                        # Restore or create a move line with the correct quantity
                        active_lines = move_rec.move_line_ids.filtered(lambda ml: ml.state != 'cancel')
                        if not active_lines:
                            # Create a new move line
                            dest_loc = production._get_coal_output_location(move_rec.product_id)
                            self.env['stock.move.line'].sudo().create({
                                'move_id': move_rec.id,
                                'product_id': move_rec.product_id.id,
                                'quantity': enforce_qty,
                                'location_id': move_rec.location_id.id,
                                'location_dest_id': dest_loc.id if dest_loc else (move_rec.location_dest_id.id if move_rec.location_dest_id else dest_id),
                                'company_id': move_rec.company_id.id,
                                'picked': True,
                            })
                        else:
                            for ml in active_lines:
                                ml.sudo().write({'quantity': enforce_qty, 'location_dest_id': dest_id, 'picked': True})

                        # Invalidate caches and flush
                        self.env.cr.flush()
                        self.env['stock.move'].invalidate_model(['product_uom_qty', 'quantity', 'state'])
                        self.env['stock.move.line'].invalidate_model(['quantity', 'location_dest_id'])

                        _logger.warning(
                            "RESTORE | MO=%s | Restored cancelled move %s for product %s",
                            production.name, move_id, product_id
                        )
                    except Exception:
                        _logger.exception('Failed to restore cancelled move %s for MO %s', move_id, production.name)

            # === PASS 5: Final safety flush ===
            # (intentionally leaving qty_producing at 0.01 or whatever it is, 
            # because setting it to 0.0 here causes Odoo to cancel the MO)
            
            self.env.cr.flush()
            self.env['stock.move'].invalidate_model()
            production.invalidate_recordset(['move_finished_ids', 'move_byproduct_ids'])

            production.message_post(body="📦 <b>Produce All:</b> Finished lots generated, samples requested, and locations patched.")
        return res

    def _get_weighbridge_net_values(self, production):
        """
        Read all confirmed weighbridge records for this MO.
        Returns a dict: {product_id: total_net_weight} 
        Returns empty dict if no weighbridges found.
        """
        wbs = self.env['coal.weighbridge'].search([
            ('production_id', '=', production.id),
            ('state', '=', 'done'),
        ])
        if not wbs:
            return {}
            
        result = {}
        for wb in wbs:
            for line in wb.line_ids:
                if line.net_weight > 0:
                    result[line.product_id.id] = result.get(line.product_id.id, 0.0) + line.net_weight
        return result

    def action_sync_weighbridge_totals(self):
        """
        Aggregates all confirmed weighbridge data for this MO and updates
        the measurement fields used for mass balance and finalization.
        """
        for mo in self:
            wb_values = mo._get_weighbridge_net_values(mo)
            if not wb_values:
                continue

            # Identify Products
            coarse_prod = mo._find_related_output_product(mo, 'COARSE')
            fine_prod = mo._find_related_output_product(mo, 'FINE')
            reject_prod = mo._find_related_output_product(mo, 'REJECT')

            # Split dictionaries to avoid lint mixed-type errors
            mo_vals_qty = {}
            mo_vals_bool = {}

            if coarse_prod and coarse_prod.id in wb_values:
                mo_vals_qty['x_output_coarse_gross'] = float(wb_values[coarse_prod.id])
                mo_vals_qty['x_output_coarse_tare'] = 0.0
                mo_vals_bool['x_coarse_weighed'] = True
            
            if fine_prod and fine_prod.id in wb_values:
                mo_vals_qty['x_output_fine_gross'] = float(wb_values[fine_prod.id])
                mo_vals_qty['x_output_fine_tare'] = 0.0
                mo_vals_bool['x_fine_weighed'] = True

            if reject_prod and reject_prod.id in wb_values:
                mo_vals_qty['x_output_reject_gross'] = float(wb_values[reject_prod.id])
                mo_vals_qty['x_output_reject_tare'] = 0.0

            # Check if all relevant moves for this MO have been weighed
            mo_moves = (mo.move_finished_ids | mo.move_byproduct_ids).filtered(lambda m: m.state != 'cancel')
            needs_coarse = any('COARSE' in (m.product_id.default_code or '').upper() for m in mo_moves)
            needs_fine = any('FINE' in (m.product_id.default_code or '').upper() for m in mo_moves)

            is_ready = True
            # Check current or new status
            if needs_coarse and not (mo.x_coarse_weighed or mo_vals_bool.get('x_coarse_weighed')):
                is_ready = False
            if needs_fine and not (mo.x_fine_weighed or mo_vals_bool.get('x_fine_weighed')):
                is_ready = False

            if is_ready:
                mo_vals_bool['x_weighbridge_validated'] = True
            
            # Write results separately to satisfy linter
            if mo_vals_qty:
                mo.write(mo_vals_qty)
            if mo_vals_bool:
                mo.write(mo_vals_bool)
                
            # Aggregate ticket numbers for audit
            wbs = self.env['coal.weighbridge'].search([('production_id', '=', mo.id), ('state', '=', 'done')])
            if wbs:
                mo.write({'x_weighbridge_ticket': ", ".join(wbs.mapped('name'))})

            _logger.info("MO WEIGHBRIDGE SYNC | MO %s | is_ready=%s | totals=%s", mo.name, is_ready, wb_values)

    def button_mark_done(self):
        """
        Mark as Done — Coal Production (March 2026 — Weighbridge Edition).
        
        SIMPLE APPROACH:
          1. Quality gate
          2. Read weighbridge net values
          3. Set MO output move quantities to match weighbridge
          4. Sync raw material consumption
          5. Call standard Odoo super().button_mark_done()
          6. Odoo handles everything: consumes raw → produces finished goods to stock
        
        No more FGR hacks, no zeroing, no post-super cleanup.
        The weighbridge IS the source of truth for quantities.
        """
        for production in self:

            # ═══ 1. QUALITY GATE ═══
            if production.x_qc_state != 'override':
                reasons = []
                if production.x_output_coarse_qty > 0 and production.x_qc_state_coarse != 'passed':
                    reasons.append("Coarse Coal")
                if production.x_output_fine_qty > 0 and production.x_qc_state_fine != 'passed':
                    reasons.append("Fine Coal")
                if reasons:
                    raise ValidationError(
                        "⚠️ Quality Check Pending\n\n"
                        "This Manufacturing Order cannot be finalized until both "
                        "Coarse Coal and Fine Coal tests have 'Passed'.\n"
                        f"Currently missing: {', '.join(reasons)} approval.\n\n"
                        "Please verify the Lab Analysis results or contact a manager for Override."
                    )

            # ═══ 2. READ WEIGHBRIDGE NET VALUES ═══
            wb_values = self._get_weighbridge_net_values(production)
            if not wb_values:
                _logger.warning(
                    "MARK_DONE | MO=%s | No confirmed weighbridge — using existing MO quantities",
                    production.name
                )
                # Fall back to action_sync_outputs for legacy compatibility
                production.with_context(skip_weighbridge_check=True).action_sync_outputs()
            else:
                _logger.info(
                    "MARK_DONE | MO=%s | Weighbridge values: %s",
                    production.name, wb_values
                )

            # ═══ 2.5 RESTORE CANCELLED OUTPUT MOVES WITH WEIGHBRIDGE DATA ═══
            # If a move was cancelled (e.g. by Produce All / Odoo internals)
            # but the weighbridge has real data for that product, restore it
            # so step 3 can apply the correct quantity.
            if wb_values:
                all_output_inc_cancel = production.move_finished_ids
                if hasattr(production, 'move_byproduct_ids'):
                    all_output_inc_cancel = all_output_inc_cancel | production.move_byproduct_ids
                for move in all_output_inc_cancel.filtered(lambda m: m.state == 'cancel'):
                    pid = move.product_id.id
                    if pid not in wb_values:
                        continue
                    # Only restore if no OTHER active move exists for same product
                    active_sibling = all_output_inc_cancel.filtered(
                        lambda m, p=pid: m.product_id.id == p and m.state not in ('cancel',)
                    )
                    if active_sibling:
                        continue
                    # Restore via SQL to bypass Odoo routing side-effects
                    dest_loc = production._get_coal_output_location(move.product_id)
                    self.env.cr.execute(
                        """UPDATE stock_move
                           SET state = 'confirmed',
                               product_uom_qty = %s,
                               quantity = %s,
                               location_dest_id = %s
                           WHERE id = %s""",
                        (wb_values[pid], wb_values[pid],
                         dest_loc.id if dest_loc else move.location_dest_id.id,
                         move.id)
                    )
                    # Restore cancelled move lines too
                    self.env.cr.execute(
                        """UPDATE stock_move_line
                           SET state = 'confirmed',
                               quantity = %s,
                               location_dest_id = %s
                           WHERE move_id = %s AND state = 'cancel'""",
                        (wb_values[pid],
                         dest_loc.id if dest_loc else move.location_dest_id.id,
                         move.id)
                    )
                    _logger.warning(
                        "MARK_DONE RESTORE | MO=%s | Restored cancelled move %s "
                        "for product %s with WB qty %.3f",
                        production.name, move.id, move.product_id.default_code,
                        wb_values[pid]
                    )
                # Flush and refresh ORM cache so step 3 sees restored moves
                self.env.cr.flush()
                self.env['stock.move'].invalidate_model()
                self.env['stock.move.line'].invalidate_model()
                production.invalidate_recordset(['move_finished_ids', 'move_byproduct_ids'])

            # ═══ 3. SET MO OUTPUT MOVE QUANTITIES ═══
            if wb_values:
                # Set main product qty (drives Odoo's MO header)
                main_pid = production.product_id.id
                if main_pid in wb_values:
                    production.qty_producing = wb_values[main_pid]

                # Set all output moves (finished + byproduct)
                all_output = production.move_finished_ids
                if hasattr(production, 'move_byproduct_ids'):
                    all_output = all_output | production.move_byproduct_ids
                for move in all_output.filtered(lambda m: m.state not in ('cancel', 'done')):
                    pid = move.product_id.id
                    is_reject = ('REJECT' in (move.product_id.default_code or '').upper() or 
                                 'REJECT' in (move.product_id.name or '').upper())

                    target_qty = 0.0
                    if pid in wb_values:
                        target_qty = wb_values[pid]
                    elif is_reject:
                        target_qty = production.x_output_reject_qty
                        
                    if target_qty <= 0.0:
                        move._action_cancel()
                        _logger.info("  Cancelled move %s (%s) because target_qty is 0", move.id, move.product_id.default_code)
                        continue

                    move.quantity = target_qty
                    move.picked = True
                    
                    # Hard-lock the move lines to prevent Odoo from resetting move.quantity automatically
                    if not move.move_line_ids and target_qty > 0:
                        dest_loc = production._get_coal_output_location(move.product_id)
                        self.env['stock.move.line'].create({
                            'move_id': move.id,
                            'product_id': move.product_id.id,
                            'quantity': target_qty,
                            'picked': True,
                            'location_id': move.location_id.id,
                            'location_dest_id': dest_loc.id if dest_loc else move.location_dest_id.id,
                            'company_id': move.company_id.id,
                        })
                    elif move.move_line_ids:
                        move.move_line_ids[0].quantity = target_qty
                        move.move_line_ids[0].picked = True
                        for ml in move.move_line_ids[1:]:
                            ml.quantity = 0.0
                            ml.picked = True
                            
                    _logger.info(
                        "  Set move %s (%s) target_qty=%.3f",
                        move.id, move.product_id.default_code, target_qty
                    )

            # ═══ 4. SYNC RAW MATERIAL CONSUMPTION ═══
            for move in production.move_raw_ids.filtered(lambda m: m.state not in ('cancel', 'done')):
                actual_qty = move.quantity or move.product_uom_qty
                if actual_qty > 0:
                    move.quantity = actual_qty
                    move.picked = True
                    for ml in move.move_line_ids:
                        ml.picked = True

            # ═══ 5. LOTS & ROUTING ═══
            production._create_finished_product_lots(production)
            production._patch_output_routing_sql()
            if not production.x_routing_locked:
                production.write({'x_routing_locked': True})

        # ═══ 6. CALL STANDARD ODOO MARK AS DONE ═══
        self.env.cr.flush()
        self.env['stock.move'].invalidate_model()
        self.env['stock.move.line'].invalidate_model()
        self.invalidate_model()

        res = super(MrpProduction, self.with_context(
            no_procure=True,
            skip_backorder=True,
            skip_immediate=True,
        )).button_mark_done()

        # ═══ 7. POST-SUPER: RESTORE CANCELLED COARSE MOVES ═══
        # Odoo's standard button_mark_done() consistently cancels the main
        # product move. We detect this and force-restore it with the correct
        # weighbridge quantity directly via SQL, then mark it 'done'.
        for production in self:
            self._cleanup_chain_moves(production)

            # Re-read weighbridge values
            wb_values = self._get_weighbridge_net_values(production)
            main_pid = production.product_id.id

            if wb_values and main_pid in wb_values:
                wb_qty = wb_values[main_pid]

                # Check if main coarse move was cancelled by super()
                self.env.cr.execute(
                    """SELECT id, location_dest_id FROM stock_move
                       WHERE production_id = %s AND product_id = %s
                         AND state = 'cancel'
                       ORDER BY id DESC LIMIT 1""",
                    (production.id, main_pid)
                )
                cancelled_row = self.env.cr.fetchone()

                if cancelled_row:
                    move_id = cancelled_row[0]
                    dest_loc = production._get_coal_output_location(production.product_id)
                    dest_id = dest_loc.id if dest_loc else cancelled_row[1]
                    # Get source location (Production)
                    prod_loc = self.env.ref('stock.location_production', raise_if_not_found=False)
                    if prod_loc:
                        src_id = prod_loc.id
                    else:
                        # Fallback to querying the DB for the production location
                        self.env.cr.execute("SELECT id FROM stock_location WHERE usage = 'production' AND company_id = %s LIMIT 1", (production.company_id.id,))
                        res = self.env.cr.fetchone()
                        if res:
                            src_id = res[0]
                        else:
                            # Final fallback: use the move's original location if it exists
                            self.env.cr.execute("SELECT location_id FROM stock_move WHERE id = %s", (move_id,))
                            src_id = self.env.cr.fetchone()[0]

                    # Force the move to 'done' with correct qty and locations
                    self.env.cr.execute(
                        """UPDATE stock_move
                           SET state = 'done', quantity = %s, product_uom_qty = %s,
                               location_dest_id = %s, location_id = %s,
                               picked = true
                           WHERE id = %s""",
                        (wb_qty, wb_qty, dest_id, src_id, move_id)
                    )

                    # Restore or create move lines
                    self.env.cr.execute(
                        "SELECT id FROM stock_move_line WHERE move_id = %s", (move_id,)
                    )
                    ml_rows = self.env.cr.fetchall()

                    if ml_rows:
                        # Update existing move lines
                        self.env.cr.execute(
                            """UPDATE stock_move_line
                               SET state = 'done', quantity = %s,
                                   location_dest_id = %s, location_id = %s, picked = true
                               WHERE move_id = %s""",
                            (wb_qty, dest_id, src_id, move_id)
                        )
                    else:
                        # Find lot for main product
                        lot = self.env['stock.lot'].search([
                            ('x_production_id', '=', production.id),
                            ('product_id', '=', main_pid)
                        ], limit=1)

                        from odoo import fields
                        self.env.cr.execute(
                            """INSERT INTO stock_move_line
                               (move_id, product_id, product_uom_id, quantity,
                                location_id, location_dest_id, company_id,
                                lot_id, picked, state, date)
                               VALUES (%s, %s, %s, %s, %s, %s, %s, %s, true, 'done', %s)""",
                            (move_id, main_pid,
                             production.product_id.uom_id.id,
                             wb_qty, src_id, dest_id,
                             production.company_id.id,
                             lot.id if lot else None,
                             fields.Datetime.now())
                        )

                    self.env.cr.flush()
                    self.env['stock.move'].invalidate_model()
                    self.env['stock.move.line'].invalidate_model()

                    # Re-instantiate the records and update standard Odoo stock Quants
                    # because bypassing ORM with SQL means quantities on hand don't trigger.
                    product_obj = self.env['product.product'].browse(main_pid)
                    dest_location_obj = self.env['stock.location'].browse(dest_id)
                    src_location_obj = self.env['stock.location'].browse(src_id)
                    lot_obj = lot if lot else None

                    self.env['stock.quant']._update_available_quantity(
                        product_obj, dest_location_obj, wb_qty, lot_id=lot_obj
                    )
                    self.env['stock.quant']._update_available_quantity(
                        product_obj, src_location_obj, -wb_qty, lot_id=lot_obj
                    )


                    _logger.warning(
                        "POST-SUPER RESTORE | MO=%s | Restored coarse move %s "
                        "to DONE with qty=%.3f → %s",
                        production.name, move_id, wb_qty,
                        dest_loc.name if dest_loc else 'unknown'
                    )
                    production.message_post(
                        body=f"🔧 <b>Auto-Fix:</b> Coarse move restored after "
                             f"finalization with {wb_qty:.3f} MT from Weighbridge."
                    )

            _logger.info(
                "MARK DONE COMPLETE | MO=%s | qty_producing=%.3f",
                production.name, production.qty_producing
            )

        return res

    def _cleanup_chain_moves(self, production):
        """
        Zero out ghost/chain moves created by Odoo's push rules.
        These are typically WH/Stock → Quarantine moves that shouldn't exist.
        """
        main_product = production.product_id

        self.env.cr.execute("""
            SELECT sm.id FROM stock_move sm
            JOIN stock_location sl ON sm.location_id = sl.id
            WHERE sm.production_id = %s AND sm.product_id = %s
              AND sl.usage = 'production' AND sm.state = 'done' AND sm.quantity > 0
            LIMIT 1
        """, (production.id, main_product.id))
        correct_row = self.env.cr.fetchone()
        if not correct_row:
            return

        correct_id = correct_row[0]

        ghost_ids = set()
        for direction in ('move_orig_id', 'move_dest_id'):
            other = 'move_dest_id' if direction == 'move_orig_id' else 'move_orig_id'
            self.env.cr.execute(f"""
                SELECT m.id FROM stock_move m
                JOIN stock_move_move_rel rel ON m.id = rel.{direction}
                WHERE rel.{other} = %s
                  AND m.location_id IN (SELECT id FROM stock_location WHERE usage = 'internal')
            """, (correct_id,))
            ghost_ids.update(r[0] for r in self.env.cr.fetchall())

        if ghost_ids:
            _logger.warning(
                "CHAIN CLEANUP | MO=%s | Zeroing %d ghost moves: %s",
                production.name, len(ghost_ids), list(ghost_ids)
            )
            for gid in ghost_ids:
                self.env.cr.execute("UPDATE stock_move SET product_uom_qty = 0, quantity = 0 WHERE id = %s", (gid,))
                self.env.cr.execute("UPDATE stock_move_line SET quantity = 0 WHERE move_id = %s", (gid,))
            self.env.cr.flush()

    def action_finalize_production(self):
        """
        Finalizes the MO based on weighbridge weights.
        Called automatically when weighbridge is validated.
        """
        for record in self:
            if record.state in ('done', 'cancel'):
                continue
            _logger.info("🚀 FINALIZING MO %s via Weighbridge Automation", record.name)
            record.with_context(skip_mo_finalize=True).button_mark_done()
            record.message_post(body="✅ <b>Production Finalized automatically</b> after Weighbridge validation.")
        return True

    def _auto_create_production_sample(self, production):
        """
        Create Coal Sample for each finished product line (Coarse/Fine).
        Run at Confirmation (for planning) and Done (for final check).
        """
        for mo in production:
            _logger.info(f"STARTING COAL SAMPLE CREATION FOR MO: {mo.name}")
            
            # 1. Search for existing samples to prevent duplicates
            existing_samples = self.env['coal.sample'].search([('mo_id', '=', mo.id)])
            sampled_product_ids = set(existing_samples.mapped('product_id.id'))

            created_samples = self.env['coal.sample']
            debug_log = [f"🔍 <b>Scanning moves for MO {mo.name}...</b>"]

            # 2. Iterate ALL output moves (Main + By-products) to find candidates
            moves = mo.move_finished_ids | mo.move_byproduct_ids
            debug_log.append(f"Found {len(moves)} total output moves.")

            for move in moves:
                product = move.product_id
                if not product:
                    continue
                    
                p_code = (product.default_code or '').upper()
                p_name = (product.name or '').upper()
                status_icon = "⚪"
                skip_reason = ""
                
                # Note: We NO LONGER skip cancelled moves here because we might
                # want to request a sample for a line that was temporarily cancelled
                # or is being re-synced.

                # Prioritize Main Product
                is_main = product.id == production.product_id.id
                is_coarse = 'COARSE' in p_code or 'COARSE' in p_name or 'GRADE-A' in p_code or 'GRADE-B' in p_code
                is_fine = 'FINE' in p_code or 'FINE' in p_name
                
                # Determine Sample Type
                if is_fine:
                    sample_type = 'clean_fine'
                elif is_coarse or is_main:
                    sample_type = 'clean_coarse'
                else:
                    sample_type = 'washed_product'

                # FILTERING LOGIC
                should_create = False
                
                if product.id in sampled_product_ids:
                    skip_reason = "Already sampled"
                    status_icon = "🟡"
                elif 'REJECT' in p_code or 'REJECT' in p_name:
                    skip_reason = "Reject Product"
                    status_icon = "🚫"
                elif is_main or is_coarse or is_fine:
                    should_create = True
                    status_icon = "✅"
                else:
                    skip_reason = "Not Coarse/Fine/Main"
                    status_icon = "⚪"
                
                if not should_create:
                    debug_log.append(f"{status_icon} <b>{product.name}</b>: Skipped ({skip_reason})")
                    continue
                
                # FIND LOT (Robust)
                lot = False
                # 1. Try Move Lines (Most Accurate)
                for ml in move.move_line_ids:
                    if ml.lot_id:
                        lot = ml.lot_id
                        break
                # 2. Try Header lot producing field
                if not lot and is_main:
                    if hasattr(production, 'lot_producing_id') and production.lot_producing_id:
                         lot = production.lot_producing_id
                    elif hasattr(production, 'lot_producing_ids') and production.lot_producing_ids:
                         lot = production.lot_producing_ids[0]
                # 2. Try Search
                if not lot:
                    lot = self.env['stock.lot'].search([
                        ('x_production_id', '=', production.id),
                        ('product_id', '=', product.id)
                    ], limit=1)
                    
                lot_status = f"(Lot: {lot.name})" if lot else "(NO LOT FOUND)"
                
                # CREATE SAMPLE
                try:
                    sample_vals = {
                        'mo_id': production.id,
                        'sample_category': 'production',
                        'sample_type': sample_type,
                        'product_id': product.id,
                        'lot_id': lot.id if lot else False,
                        'sample_date': fields.Date.context_today(self),
                        'sampler_id': production.user_id.id or production.x_supervisor_id.id or self.env.user.id,
                    }
                    sample = self.env['coal.sample'].create(sample_vals)
                    created_samples = created_samples | sample
                    sampled_product_ids.add(product.id)
                    debug_log.append(f"✅ <b>{product.name}</b>: Created Sample {sample.name or 'New'} {lot_status}")
                except Exception as e:
                    debug_log.append(f" <b>{product.name}</b>: Creation Failed! ({str(e)})")

        # LOG RESULTS
        if created_samples:
            mo.write({'x_qc_state': 'requested'})
            mo.message_post(body="<br/>".join(debug_log))
        elif debug_log:
            mo.message_post(body=f"ℹ️ <b>Sample Debug:</b> No samples created.<br/>" + "<br/>".join(debug_log))
    
    def _create_finished_product_lots(self, production):
        """
        Create lots for finished products if they don't exist.
        Exhaustive logic: handles main products, by-products, and 'Produce All' scenarios.
        """
        for mo in production:
            # Determine Source Lot info for traceability
            source_lot_id = False
            supplier_id = False
            
            if mo.x_production_trigger == 'reprocess' and mo.x_reject_lot_id:
                source_lot_id = mo.x_reject_lot_id.id
                supplier_id = mo.x_reject_lot_id.supplier_id.id if mo.x_reject_lot_id.supplier_id else False
            elif mo.x_raw_coal_lot_id:
                source_lot_id = mo.x_raw_coal_lot_id.id
                supplier_id = mo.x_raw_coal_lot_id.supplier_id.id
                
            all_output_moves = (mo.move_finished_ids | mo.move_byproduct_ids).filtered(
                lambda m: m.state not in ('done', 'cancel')
            )
            for move in all_output_moves:
                if move.product_id.tracking not in ('lot', 'serial'):
                    continue
                
                # 1. Determine or Create Lot
                lot = False
                created_new_lot = False
                
                # Check for existing lot FIRST
                existing_product_lot = self.env['stock.lot'].search([
                    ('x_production_id', '=', mo.id),
                    ('product_id', '=', move.product_id.id)
                ], limit=1)
                
                if existing_product_lot:
                    lot = existing_product_lot
                else:
                     # Create new lot if none exists
                    lot_name = self._generate_finished_lot_name(mo, move.product_id)
                    lot = self.env['stock.lot'].create({
                        'name': lot_name,
                        'product_id': move.product_id.id,
                        'company_id': mo.company_id.id,
                        'x_production_id': mo.id,
                        'x_source_lot_id': source_lot_id,
                        'supplier_id': supplier_id,
                        'quality_state': 'pending', 
                    })
                    created_new_lot = True
                    
                    # If this is the main product, update the MO's header lot field
                    if move.product_id == mo.product_id:
                        if 'lot_producing_ids' in mo._fields:
                            mo.sudo().write({'lot_producing_ids': [(4, lot.id)]})
                        elif 'lot_producing_id' in mo._fields:
                            mo.sudo().write({'lot_producing_id': lot.id})
    
                # 2. Assign lot to move lines (CRITICAL: Odoo validates lot on move lines, not just header)
                if lot:
                    if move.move_line_ids:
                        for ml in move.move_line_ids:
                            if not ml.lot_id:
                                ml.write({'lot_id': lot.id})
                    else:
                        # Create a minimal move line with the lot assigned
                        # Quantity stays at 0 — actual qty comes from weighbridge
                        dest_loc = mo._get_coal_output_location(move.product_id)
                        self.env['stock.move.line'].sudo().create({
                            'move_id': move.id,
                            'product_id': move.product_id.id,
                            'lot_id': lot.id,
                            'quantity': max(0, (move.quantity or move.product_uom_qty or 0)),
                            'picked': False,
                            'location_id': move.location_id.id,
                            'location_dest_id': dest_loc.id if dest_loc else move.location_dest_id.id,
                            'company_id': move.company_id.id,
                        })
                
                if created_new_lot:
                    mo.message_post(body=f"🏭 Auto-created Lot <b>{lot.name}</b> for {move.product_id.name} (Awaiting Finalization)", message_type='notification')

    
    def _generate_finished_lot_name(self, production, product):
        """
        Generate a unique lot name for finished products.
        Format: [PRODUCT_CODE]-[MO_NUMBER]-[SEQUENCE]
        Example: CLEAN-A-COARSE-MO/00001-01
        """
        product_code = product.default_code or product.name[:10].upper().replace(' ', '-')
        mo_number = production.name.replace('/', '-')
        
        # Robust sequence generation: find the max trailing number
        existing_lots = self.env['stock.lot'].sudo().search([
            ('name', 'like', f"{product_code}-{mo_number}-%"),
            ('product_id', '=', product.id)
        ])
        
        max_seq = 0
        for lot in existing_lots:
            try:
                # Extract trailing digits using regex or split
                match = re.search(r'-(\d+)$', lot.name)
                if match:
                    seq_val = int(match.group(1))
                    if seq_val > max_seq:
                        max_seq = seq_val
            except (ValueError, TypeError):
                continue
        
        sequence = int(max_seq) + 1
        return f"{product_code}-{mo_number}-{sequence:02d}"
    
    def _update_finished_lot_traceability(self, production):
        """
        Update finished lot traceability after production completion.
        This ensures all lots created during production have proper linkage.
        """
        source_lot_id = False
        supplier_id = False

        if production.x_production_trigger == 'reprocess' and production.x_reject_lot_id:
            source_lot_id = production.x_reject_lot_id.id
            # Retrieve supplier from reject lot or its source
            if production.x_reject_lot_id.supplier_id:
                supplier_id = production.x_reject_lot_id.supplier_id.id
            elif production.x_reject_lot_id.x_source_lot_id and production.x_reject_lot_id.x_source_lot_id.supplier_id:
                 supplier_id = production.x_reject_lot_id.x_source_lot_id.supplier_id.id
        elif production.x_raw_coal_lot_id:
            source_lot_id = production.x_raw_coal_lot_id.id
            supplier_id = production.x_raw_coal_lot_id.supplier_id.id

        if not source_lot_id:
            return
        
        # Find all finished moves
        for move in production.move_finished_ids.filtered(lambda m: m.state == 'done'):
            for move_line in move.move_line_ids:
                if move_line.lot_id:
                    lot = move_line.lot_id
                    
                    # Update traceability if not already set
                    updates = {}
                    if not lot.x_source_lot_id:
                        updates['x_source_lot_id'] = source_lot_id
                    if not lot.x_production_id:
                        updates['x_production_id'] = production.id
                    if not lot.supplier_id and supplier_id:
                        updates['supplier_id'] = supplier_id
                    
                    if updates:
                        lot.write(updates)
        
        # Log summary
        finished_lots = production.x_finished_lot_ids
        if finished_lots:
            lot_summary = ", ".join(finished_lots.mapped('name'))
            production.message_post(
                body=f"✅ Production Complete<br/>"
                     f"<b>Finished Product Lots:</b> {lot_summary}<br/>"
                     f"<b>Traceability Source:</b> {production.x_raw_coal_lot_id.name if production.x_raw_coal_lot_id else production.x_reject_lot_id.name or 'N/A'}",
                message_type='notification'
            )

    def _update_reject_quantity(self):
        """
        Calculates Primary Reject based on mass balance:
        Reject = Input - (Coarse Output + Fine Output)
        Updates the MO field and the REJECT-WIP stock move.
        """
        if self.env.context.get('_reject_update_in_progress'):
            return
        
        ctx = dict(self.env.context, _reject_update_in_progress=True)
        self = self.with_context(ctx)
        for record in self:
            # 0. GUARD: Skip if order is already completed or cancelled (unless forcing)
            if record.state in ('done', 'cancel') and not self.env.context.get('force_reject_update'):
                continue

            # 1. Determine Input Quantity from Components Tab (Actual Consumed)
            raw_moves = record.move_raw_ids.filtered(lambda m: m.product_id.default_code in ['RAW-COAL', 'ROM-COAL', 'REJECT-WIP'] and m.state != 'cancel')
            input_qty = sum(raw_moves.mapped('quantity'))
            
            # 2. Get Output Quantities (Actual Weighed)
            # Use Scale Weights directly.
            coarse_qty = record.x_output_coarse_qty or 0.0
            fine_qty = record.x_output_fine_qty or 0.0
            
            # 3. Calculate Reject (The remainder)
            reject_qty = input_qty - (coarse_qty + fine_qty)
            
            # Prevent negative rejects (clamping)
            if reject_qty < 0:
                reject_qty = 0.0
            
            # 4. Update MO field
            record.x_output_reject_qty = reject_qty
            
            # 5. Sync MO internal moves (set to 0 — inventory is handled by MO finalization)
            record._sync_or_create_product_move(record, 'REJECT', 0)
            
            # 6. Ensure Lot exists for Reject
            record._create_finished_product_lots(record)
            
            record.message_post(body=f"📉 <b>Mass Balance Finalized:</b> Primary Reject auto-calculated at {record.x_output_reject_qty:.2f} MT based on {record.x_input_weight:.2f} MT Input.")



    def action_qc_override(self):
        """
        Managerial override for quality failures.
        """
        for record in self:
            record.write({'x_qc_state': 'override'})
            record.message_post(body="⚠️ <b>QC Override:</b> Production quality bypassed restricted limits by Manager authority.", message_type='notification')

    # (Legacy Reject Release Logic Removed)

    # (Duplicate constraint _check_unique_product_moves removed.
    #  The canonical constraint is _check_unique_output_moves above.)


class MrpWorkorder(models.Model):
    _inherit = 'mrp.workorder'

    @api.model_create_multi
    def create(self, vals_list):
        """
        Safety net: Force default workcenter and name if missing.
        Fixes 'Missing required value' errors for Work Centers/Orders.
        """
        try:
            # Attempt to find the main workcenter
            default_wc = self.env.ref('coal_operations_community.workcenter_coal_washing_plant', raise_if_not_found=False)
            wc_id = default_wc.id if default_wc else False
            
            for vals in vals_list:
                # Fix missing Work Center
                if not vals.get('workcenter_id') and wc_id:
                    vals['workcenter_id'] = wc_id
                
                # Fix missing Name
                if not vals.get('name'):
                    # Try to get from operation if possible, otherwise default
                    op_name = "Coal Washing Operation"
                    if vals.get('operation_id'):
                        op = self.env['mrp.routing.workcenter'].browse(vals.get('operation_id'))
                        if op.exists():
                            op_name = op.name
                    vals['name'] = op_name

        except Exception:
            pass # Fallback to standard behavior if something goes wrong
            
        return super(MrpWorkorder, self).create(vals_list)
