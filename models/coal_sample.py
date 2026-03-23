# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.exceptions import ValidationError

class CoalSample(models.Model):
    _name = 'coal.sample'
    _description = 'Coal Sample Management'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'sample_date desc, id desc'

    # ===== IDENTIFICATION =====
    name = fields.Char(
        string='Sample Code',
        required=True,
        copy=False,
        readonly=True,
        default=lambda self: 'New',
        tracking=True
    )
    
    # ===== SAMPLE CATEGORY & TYPE =====
    sample_category = fields.Selection([
        ('raw_coal', 'Raw Coal (Incoming)'),
        ('production', 'Production (Washed)'),
        ('dispatch', 'Dispatch (Outgoing)'),
    ], string='Sample Category', required=True, default='raw_coal', tracking=True)
    
    sample_type = fields.Selection([
        ('raw_feed', 'Raw Feed'),
        ('rom_truck', 'ROM Truck Sample'),
        ('stockpile', 'Stockpile Sample'),
        ('washed_product', 'Washed Product'),
        ('clean_coarse', 'Clean Coal - Coarse'),
        ('clean_fine', 'Clean Coal - Fine'),
        ('reject', 'Reject Sample'),
        ('composite', 'Composite Sample'),
        ('loading', 'Loading Sample'),
        ('vessel', 'Vessel Sample'),
        ('other', 'Other'),
    ], string='Sample Type', required=True, default='raw_feed', tracking=True)
    
    other_sample_type = fields.Char(string='Other Sample Type')
    
    sample_date = fields.Date(
        string='Sample Date',
        required=True,
        default=fields.Date.context_today,
        tracking=True
    )
    
    sample_time = fields.Float(string='Sample Time (Hours)')
    
    sampler_id = fields.Many2one(
        'res.users',
        string='Sampled By',
        required=True,
        default=lambda self: self.env.user,
        tracking=True
    )

    # ===== SAMPLING PARAMETERS =====
    nominal_top_size = fields.Float(string='Nominal Top Size (mm)', tracking=True)
    
    sampling_method = fields.Selection([
        ('moving_stream', 'Moving Stream (ASTM D2234)'),
        ('static_pile', 'Static Pile'),
        ('other', 'Other'),
    ], string='Sampling Method', default='moving_stream', tracking=True)
    
    other_sampling_method = fields.Char(string='Other Method Details')
    
    number_of_increments = fields.Integer(string='Number of Increments', default=10, tracking=True)
    
    gross_sample_mass = fields.Float(string='Gross Sample Mass (MT)', digits=(10, 4), tracking=True)
    
    # ===== CHAIN OF CUSTODY =====
    seal_number = fields.Char(string='Seal / Tag Number', tracking=True)
    container_number = fields.Char(string='Container / Bag ID')
    weather_condition = fields.Selection([
        ('sunny', 'Sunny'), 
        ('rain', 'Rain'), 
        ('overcast', 'Overcast')
    ], string='Weather')
    
    # ===== TRACEABILITY LINKS =====
    lot_id = fields.Many2one('stock.lot', string='Coal Lot', tracking=True)
    picking_id = fields.Many2one('stock.picking', string='Stock Picking')
    gate_pass_id = fields.Many2one('coal.gate.pass', string='Gate Pass')
    mo_id = fields.Many2one('mrp.production', string='Manufacturing Order')
    # finished_receipt_id = fields.Many2one('coal.finished.receipt', string='Finished Goods Receipt')
    
    # Backward-compatible alias for old views/DB references
    production_id = fields.Many2one(
        'mrp.production', string='Production Order',
        related='mo_id', store=True, readonly=False)
    
    sale_order_id = fields.Many2one('sale.order', string='Sales Order')
    
    product_id = fields.Many2one('product.product', string='Product', related='lot_id.product_id', store=True, readonly=False)
    
    # ===== LAB ANALYSIS LINK =====
    analysis_ids = fields.One2many('coal.lab.analysis', 'sample_id', string='Lab Analyses')
    analysis_count = fields.Integer(string='Analysis Count', compute='_compute_analysis_count')
    
    # ===== STATUS WORKFLOW =====
    state = fields.Selection([
        ('draft', 'Draft'),
        ('collected', 'Collected'),
        ('sent_to_lab', 'Sent to Lab'),
        ('analysed', 'Analysed'),
        ('pass', 'Passed'), 
        ('fail', 'Failed'),
    ], string='Status', default='draft', tracking=True)
    
    sent_to_lab = fields.Boolean(compute='_compute_sent_to_lab', store=True)
    notes = fields.Text(string='Notes / Remarks')
    
    # ===== SMART DEFAULTS & CATEGORY ASSIGNMENT =====
    @api.onchange('lot_id')
    def _onchange_lot(self):
        if self.lot_id:
            if not self.product_id:
                self.product_id = self.lot_id.product_id
            
            # Auto-link picking and gate pass from the lot's incoming move
            if not self.picking_id:
                move_line = self.env['stock.move.line'].search([
                    ('lot_id', '=', self.lot_id.id),
                    ('picking_id.picking_type_id.code', '=', 'incoming'),
                    ('picking_id.state', 'not in', ['cancel'])
                ], order='id desc', limit=1)
                
                if move_line and move_line.picking_id:
                    self.picking_id = move_line.picking_id.id
                    if not self.gate_pass_id and move_line.picking_id.gate_pass_id:
                        self.gate_pass_id = move_line.picking_id.gate_pass_id.id
        return {}

    @api.onchange('mo_id')
    def _onchange_mo_id(self):
        if self.mo_id:
            self.sample_category = 'production'
            self.sample_type = 'washed_product'
        return {}

    @api.onchange('picking_id', 'gate_pass_id')
    def _onchange_incoming(self):
        if self.picking_id or self.gate_pass_id:
            self.sample_category = 'raw_coal'
            self.sample_type = 'raw_feed'
        return {}

    @api.onchange('sale_order_id')
    def _onchange_sale(self):
        if self.sale_order_id:
            self.sample_category = 'dispatch'
            self.sample_type = 'loading'
        return {}

    # ===== COMPUTED METHODS =====
    @api.depends('analysis_ids')
    def _compute_analysis_count(self):
        for record in self:
            record.analysis_count = len(record.analysis_ids)
    
    @api.depends('state')
    def _compute_sent_to_lab(self):
        for record in self:
            record.sent_to_lab = record.state in ('sent_to_lab', 'analysed', 'pass', 'fail')
    
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code('coal.sample') or 'New'
            
            # Smart category assignment
            if not vals.get('sample_category'):
                if vals.get('mo_id'):
                    vals['sample_category'] = 'production'
                    if not vals.get('sample_type'):
                        vals['sample_type'] = 'washed_product'
                elif vals.get('picking_id') or vals.get('gate_pass_id'):
                    vals['sample_category'] = 'raw_coal'
                elif vals.get('sale_order_id'):
                    vals['sample_category'] = 'dispatch'
                    
            # Auto-link picking on create if lot is provided but no picking
            if vals.get('lot_id') and not vals.get('picking_id'):
                move_line = self.env['stock.move.line'].search([
                    ('lot_id', '=', vals['lot_id']),
                    ('picking_id.picking_type_id.code', '=', 'incoming'),
                    ('picking_id.state', 'not in', ['cancel'])
                ], order='id desc', limit=1)
                if move_line and move_line.picking_id:
                    vals['picking_id'] = move_line.picking_id.id
                    if not vals.get('gate_pass_id') and move_line.picking_id.gate_pass_id:
                        vals['gate_pass_id'] = move_line.picking_id.gate_pass_id.id
                        
            # Ensure category is set if we just auto-linked a picking
            if vals.get('picking_id') and not vals.get('sample_category'):
                vals['sample_category'] = 'raw_coal'

        return super().create(vals_list)
    
    # ===== WORKFLOW ACTIONS =====
    def action_collect(self):
        self.write({'state': 'collected'})
        # Ensure an analysis exists when confirmed
        for record in self:
            if not record.analysis_ids:
                self.env['coal.lab.analysis'].create({
                    'sample_id': record.id,
                    'lot_id': record.lot_id.id if record.lot_id else False,
                    'product_id': record.product_id.id if record.product_id else False,
                    'test_type': 'complete' if record.sample_category == 'production' else 'moisture',
                    'analysis_date': fields.Date.today(),
                    'analyst_id': self.env.user.id,
                })
            
            # 3. Notify MO of sample collection (Don't close yet, wait for weights)
            if record.sample_category == 'production' and record.mo_id:
                record.mo_id.message_post(body=f"📝 <b>Sample Collected:</b> {record.name}. MO remains active for weighbridge entry after QC approval.")
    
    def action_send_to_lab(self):
        self.write({'state': 'sent_to_lab'})
    
    def action_mark_analysed(self):
        self.write({'state': 'analysed'})

    # ===== SMART BUTTON ACTIONS =====
    def action_view_analyses(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Lab Analyses',
            'res_model': 'coal.lab.analysis',
            'view_mode': 'list,form',
            'domain': [('sample_id', '=', self.id)],
            'context': {'default_sample_id': self.id, 'default_lot_id': self.lot_id.id},
        }
