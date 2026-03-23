# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

class CoalGatePass(models.Model):
    _name = 'coal.gate.pass'
    _description = 'Coal Gate Pass (Security)'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'time_in desc, id desc'

    # ===== IDENTIFICATION =====
    name = fields.Char(string='Pass Number', required=True, copy=False, readonly=True, default=lambda self: 'New', tracking=True)
    
    # ===== TRUCK & DRIVER INFO =====
    truck_plate = fields.Char(string='Truck Plate Number', required=True, tracking=True)
    driver_name = fields.Char(string='Driver Name', required=True, tracking=True)
    driver_license = fields.Char(string='Driver License #')
    transporter_id = fields.Many2one('res.partner', string='Transporter')

    # ===== ENTRY DETAILS =====
    pass_type = fields.Selection([
        ('inbound', 'Inbound (Raw Coal)'),
        ('outbound', 'Outbound (Dispatch)'),
        ('internal', 'Internal'),
        ('visitor', 'Visitor'),
    ], string='Pass Type', required=True, default='inbound', tracking=True)
    
    # ===== LINKS =====
    purchase_order_id = fields.Many2one('purchase.order', string='Purchase Order')
    sale_order_id = fields.Many2one('sale.order', string='Sale Order')
    
    # Smart Button Link (Reverse Relation) - KEPT IN MODEL FOR DB LINK, HIDDEN IN VIEW
    picking_ids = fields.One2many('stock.picking', 'gate_pass_id', string='Receipts/Dispatches')
    picking_count = fields.Integer(compute='_compute_picking_count')
    
    # ===== TIMESTAMPS =====
    time_in = fields.Datetime(string='Time In', default=fields.Datetime.now, required=True, tracking=True)
    time_out = fields.Datetime(string='Time Out', tracking=True)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('checked_in', 'Checked In'),
        ('approved', 'Approved'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled')
    ], string='Status', default='draft', tracking=True)
    
    notes = fields.Text(string='Remarks')
    security_remarks = fields.Text(string='Security Remarks')

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code('coal.gate.pass') or 'New'
        return super().create(vals_list)

    @api.depends('picking_ids')
    def _compute_picking_count(self):
        for record in self:
            record.picking_count = len(record.picking_ids)

    # ===== AUTOMATION TRIGGER (STEP 1: Check In) =====
    def action_check_in(self):
        self.write({'state': 'checked_in', 'time_in': fields.Datetime.now()})
        self.message_post(body="Gate Pass Checked In. Pending Approval for Inventory Receipt creation.")

    # ===== AUTOMATION TRIGGER (STEP 2: Approve & Create Receipt/Delivery) =====
    def action_approve(self):
        """Approved Gate Pass and triggers Receipt or Delivery creation."""
        for rec in self:
            if rec.state != 'checked_in':
                continue
                
            picking = False
            
            if rec.pass_type == 'inbound':
                if not rec.purchase_order_id:
                    raise ValidationError("Please link a Purchase Order before approving an inbound Gate Pass.")

                # Allow creation only if PO is confirmed or sent (active)
                if rec.purchase_order_id.state not in ['purchase', 'done', 'sent']:
                    rec.message_post(body=f"Cannot create receipt: Purchase Order {rec.purchase_order_id.name} is still in '{rec.purchase_order_id.state}' state. Please Confirm the PO first.")
                    continue
                
                picking = rec._auto_process_receipt()
                
            elif rec.pass_type == 'outbound':
                if not rec.sale_order_id:
                    raise ValidationError("Please link a Sale Order before approving an outbound Gate Pass.")
                    
                # Allow creation only if SO is confirmed (sale or done)
                if rec.sale_order_id.state not in ['sale', 'done']:
                    rec.message_post(body=f"Cannot create delivery: Sale Order {rec.sale_order_id.name} is still in '{rec.sale_order_id.state}' state. Please Confirm the SO first.")
                    continue
                    
                picking = rec._auto_process_delivery()
            
            # Step 2: Update state only if picking was handled (or not applicable)
            rec.write({'state': 'approved'})
            rec.message_post(body="Gate Pass Approved.")
            
            # feedback
            if rec.pass_type in ['inbound', 'outbound'] and not picking:
                rec.message_post(body="Status set to Approved, but no Inventory operation was created (Order might be fully completed or no items found).")

            # Notification for the last approved record in the batch
            if picking:
                return {
                    'type': 'ir.actions.client', 
                    'tag': 'display_notification',
                    'params': {
                        'title': 'Approval Successful', 
                        'message': f'Gate Pass approved and linked to {picking.name}.', 
                        'type': 'success', 
                        'sticky': False
                    }
                }
        return True

    def _auto_process_receipt(self):
        """Finds or creates receipt and RETURNS it."""
        self.ensure_one()
        
        # 1. Search for existing pending picking (by PO link or origin name)
        picking = self.env['stock.picking'].search([
            '|', ('purchase_id', '=', self.purchase_order_id.id), ('origin', '=', self.purchase_order_id.name),
            ('picking_type_code', '=', 'incoming'),
            ('state', 'not in', ['done', 'cancel']),
            ('gate_pass_id', 'in', [False, self.id]) 
        ], limit=1, order='id asc')
        
        if picking:
            picking.write({'gate_pass_id': self.id})
            picking_link = f"<a href='/web#id={picking.id}&model=stock.picking&view_type=form'>{picking.name}</a>"
            self.message_post(body=f"Automatically linked to existing Receipt: {picking_link}")
        else:
            # 2. Prepare Data for New Picking
            picking_type_id = self.purchase_order_id.picking_type_id.id
            if not picking_type_id:
                pt = self.env['stock.picking.type'].search([
                    ('code', '=', 'incoming'),
                    ('warehouse_id.company_id', '=', self.env.company.id)
                ], limit=1)
                picking_type_id = pt.id
            
            # Destination: Raw Coal Stock (Preferred) or Default
            dest_loc_id = False
            # Find Raw Coal Stock
            raw_coal_loc = self.env['stock.location'].search([
                ('name', '=', 'Raw Coal Stock'), 
                ('usage', '=', 'internal'),
                ('company_id', '=', self.env.company.id)
            ], limit=1)
            
            if raw_coal_loc:
                dest_loc_id = raw_coal_loc.id
            elif picking_type_id:
                 pt_obj = self.env['stock.picking.type'].browse(picking_type_id)
                 dest_loc_id = pt_obj.default_location_dest_id.id
            
            # Fallback destination
            if not dest_loc_id:
                 dest_loc_id = self.env.ref('stock.stock_location_stock', raise_if_not_found=False).id
                 if not dest_loc_id:
                     # Ultra fallback
                     dest_loc_id = self.env['stock.location'].search([('usage','=','internal')], limit=1).id

            # Source: Supplier
            supplier_loc_id = self.purchase_order_id.partner_id.property_stock_supplier.id
            if not supplier_loc_id:
                 supplier_loc_id = self.env.ref('stock.stock_location_suppliers').id

            # 3. Prepare Moves
            moves_list = []
            for line in self.purchase_order_id.order_line:
                if line.display_type: continue # Skip notes/sections
                qty_remaining = line.product_qty - line.qty_received
                if qty_remaining > 0:
                    # Cascading safe UOM extraction
                    uom = getattr(line, 'product_uom', False)
                    if not uom:
                        uom = getattr(line.product_id, 'uom_po_id', False) or getattr(line.product_id, 'uom_id', False)
                    
                    uom_id = uom.id if uom else False
                    
                    moves_list.append((0, 0, {
                        'product_id': line.product_id.id,
                        'product_uom_qty': qty_remaining,
                        'product_uom': uom_id,
                        'location_id': supplier_loc_id,
                        'location_dest_id': dest_loc_id,
                    }))
            
            # 4. Create Picking (Only if moves exist)
            if moves_list:
                picking = self.env['stock.picking'].create({
                    'picking_type_id': picking_type_id,
                    'partner_id': self.purchase_order_id.partner_id.id,
                    'origin': self.purchase_order_id.name,
                    'gate_pass_id': self.id,
                    'location_dest_id': dest_loc_id,
                    'location_id': supplier_loc_id,
                    'move_ids': moves_list
                })
                
                # Force confirmation if still in draft
                if picking.state == 'draft':
                    picking.action_confirm()
                
                picking.action_assign()
                
                picking_link = f"<a href='/web#id={picking.id}&model=stock.picking&view_type=form'>{picking.name}</a>"
                self.message_post(body=f"Automatically created and confirmed Receipt: {picking_link}")
            else:
                # No items remaining to receive
                po_name = self.purchase_order_id.name
                self.message_post(body=f"Status set to Approved, but NO Receipt was created. Check PO {po_name}: It might be fully received or still in 'Draft' state.")
                return False
        return picking

    def _auto_process_delivery(self):
        """Finds or creates delivery order (outgoing picking) and RETURNS it."""
        self.ensure_one()
        
        # 1. Search for existing pending picking (by SO link or origin name)
        picking = self.env['stock.picking'].search([
            '|', ('sale_id', '=', self.sale_order_id.id), ('origin', '=', self.sale_order_id.name),
            ('picking_type_code', '=', 'outgoing'),
            ('state', 'not in', ['done', 'cancel']),
            ('gate_pass_id', 'in', [False, self.id]) 
        ], limit=1, order='id asc')
        
        if picking:
            picking.write({'gate_pass_id': self.id})
            picking_link = f"<a href='/web#id={picking.id}&model=stock.picking&view_type=form'>{picking.name}</a>"
            self.message_post(body=f"Automatically linked to existing Delivery: {picking_link}")
            return picking
            
        else:
            # Note: Odoo standard creates the delivery order when SO is confirmed.
            # If we don't find one, it could be that the SO is not set to deliver anything,
            # or the routes are not standard. Let's try to create one manually if missing.
            self.message_post(body=f"Could not find an active Delivery Order for Sale Order {self.sale_order_id.name}. Creating one might require specific routing. Please ensure SO is confirmed and DO is generated.")
            
            return False


    def action_complete(self):
        self.write({'state': 'completed', 'time_out': fields.Datetime.now()})
        
    def action_print_gate_pass(self):
        return self.env.ref('coal_operations_community.action_report_gate_pass').report_action(self)

    # VIEW PICKINGS HELPER (Back-end use mostly now)
    def action_view_pickings(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Linked Transfers',
            'res_model': 'stock.picking',
            'view_mode': 'list,form',
            'domain': [('gate_pass_id', '=', self.id)],
            'target': 'current',
            'context': {'default_gate_pass_id': self.id}
        }
    
    def action_create_grn(self):
        return self.action_view_pickings()
