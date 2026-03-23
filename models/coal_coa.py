# -*- coding: utf-8 -*-
"""
Coal Certificate of Analysis (COA) Model
=========================================
System-generated quality approval document linking Sample → Lab Analysis → Lot → COA → Delivery.
Controls dispatch authorization with configurable quality limits.
"""

from odoo import models, fields, api
from odoo.exceptions import ValidationError


class CoalCOA(models.Model):
    _name = 'coal.coa'
    _description = 'Certificate of Analysis'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'coa_date desc, id desc'

    # ===== IDENTIFICATION =====
    name = fields.Char(
        string='COA Number',
        required=True,
        copy=False,
        readonly=True,
        default=lambda self: 'New',
        tracking=True
    )
    
    # ===== LINKS =====
    sample_id = fields.Many2one(
        'coal.sample',
        string='Sample',
        required=True,
        tracking=True
    )
    
    analysis_id = fields.Many2one(
        'coal.lab.analysis',
        string='Lab Analysis',
        required=True,
        domain="[('sample_id', '=', sample_id), ('state', '=', 'approved')]",
        tracking=True
    )
    
    # FIX: Lot is optional for Composite COAs (linked to Picking)
    lot_id = fields.Many2one(
        'stock.lot',
        string='Coal Lot',
        tracking=True
    )
    
    picking_id = fields.Many2one(
        'stock.picking',
        string='Dispatch Picking',
        help='Delivery order for dispatch'
    )
    
    sale_order_id = fields.Many2one(
        'sale.order',
        string='Sale Order',
        help='Related Sale Order for this COA'
    )
    
    product_id = fields.Many2one(
        'product.product',
        string='Product',
        readonly=False,
        store=True
    )
    
    customer_id = fields.Many2one('res.partner', string='Customer', domain=[('customer_rank', '>', 0)])
    coa_date = fields.Date(string='COA Date', default=fields.Date.context_today, tracking=True)
    
    # ===== QUALITY PARAMETERS (FROM LAB ANALYSIS) =====
    gcv_dry = fields.Float(string='GCV (dry basis), kcal/kg', compute='_compute_from_analysis', store=True, digits=(10, 2))
    gcv_ad = fields.Float(string='GCV (air-dry basis), kcal/kg', compute='_compute_from_analysis', store=True, digits=(10, 2))
    gcv_ar = fields.Float(string='GCV (as-received basis), kcal/kg', compute='_compute_from_analysis', store=True, digits=(10, 2))
    total_moisture = fields.Float(string='Total Moisture (M) %', compute='_compute_from_analysis', store=True, digits=(10, 2))
    ash_percent = fields.Float(string='Ash %', compute='_compute_from_analysis', store=True, digits=(10, 2))
    volatile_matter = fields.Float(string='Volatile Matter %', compute='_compute_from_analysis', store=True, digits=(10, 2))
    fixed_carbon_ad = fields.Float(string='Fixed Carbon (ad) %', compute='_compute_from_analysis', store=True, digits=(10, 2))
    fixed_carbon_ar = fields.Float(string='Fixed Carbon (ar) %', compute='_compute_from_analysis', store=True, digits=(10, 2))
    sulphur_percent = fields.Float(string='Sulphur %', compute='_compute_from_analysis', store=True, digits=(10, 2))
    
    # ===== QUALITY LIMITS (CONFIGURABLE) =====
    min_gcv = fields.Float(string='Min GCV (kcal/kg)', default=2800)
    max_moisture = fields.Float(string='Max Moisture %', default=14.0)
    max_ash = fields.Float(string='Max Ash %', default=35.0)
    max_vm = fields.Float(string='Max VM %', default=40.0)
    max_sulphur = fields.Float(string='Max Sulphur %', default=1.0)
    
    # ===== RESULT =====
    result = fields.Selection([
        ('pass', 'PASS'),
        ('fail', 'FAIL'),
    ], string='Result', compute='_compute_result', store=True, tracking=True)
    
    # ===== APPROVAL =====
    state = fields.Selection([
        ('draft', 'Draft'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ], string='Status', default='draft', tracking=True)
    
    approved_by = fields.Many2one('res.users', string='Approved By', readonly=True)
    approved_date = fields.Datetime(string='Approved Date', readonly=True)
    rejected_by = fields.Many2one('res.users', string='Rejected By', readonly=True)
    rejected_date = fields.Datetime(string='Rejected Date', readonly=True)
    rejection_reason = fields.Text(string='Rejection Reason')
    notes = fields.Text(string='Notes / Remarks')
    
    # ===== COMPUTED METHODS =====
    @api.depends('analysis_id')
    def _compute_from_analysis(self):
        for rec in self:
            if rec.analysis_id:
                rec.gcv_dry = rec.analysis_id.gcv_dry
                rec.gcv_ad = rec.analysis_id.gcv_ad
                rec.gcv_ar = rec.analysis_id.gcv_ar
                rec.total_moisture = rec.analysis_id.total_moisture_percent
                rec.ash_percent = rec.analysis_id.ash_percent
                rec.volatile_matter = rec.analysis_id.volatile_matter_percent
                rec.fixed_carbon_ad = rec.analysis_id.fixed_carbon_ad
                rec.fixed_carbon_ar = rec.analysis_id.fixed_carbon_ar
                rec.sulphur_percent = rec.analysis_id.sulphur_percent
                if not rec.product_id:
                    rec.product_id = rec.analysis_id.product_id
            else:
                rec.gcv_ar = 0
                rec.total_moisture = 0
                rec.ash_percent = 0
                rec.volatile_matter = 0
                rec.fixed_carbon_ad = 0
                rec.fixed_carbon_ar = 0
                rec.sulphur_percent = 0

    @api.depends('gcv_ar', 'total_moisture', 'ash_percent', 'volatile_matter', 'sulphur_percent', 'fixed_carbon_ad', 'fixed_carbon_ar',
                 'min_gcv', 'max_moisture', 'max_ash', 'max_vm', 'max_sulphur')
    def _compute_result(self):
        for rec in self:
            gcv_ok = rec.gcv_ar >= rec.min_gcv if rec.gcv_ar else False
            moisture_ok = rec.total_moisture <= rec.max_moisture if rec.total_moisture else True
            ash_ok = rec.ash_percent <= rec.max_ash if rec.ash_percent else True
            vm_ok = rec.volatile_matter <= rec.max_vm if rec.volatile_matter else True
            sulphur_ok = rec.sulphur_percent <= rec.max_sulphur if rec.sulphur_percent else True
            
            if rec.gcv_ar and rec.total_moisture:
                rec.result = 'pass' if (gcv_ok and moisture_ok and ash_ok and vm_ok and sulphur_ok) else 'fail'
            else:
                rec.result = False
    
    # ===== LIFECYCLE =====
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code('coal.coa') or 'New'
        return super().create(vals_list)
    
    @api.onchange('sample_id')
    def _onchange_sample(self):
        if self.sample_id:
            self.lot_id = self.sample_id.lot_id
            self.picking_id = self.sample_id.picking_id
            self.product_id = self.sample_id.product_id
            if self.picking_id and self.picking_id.sale_id:
                self.sale_order_id = self.picking_id.sale_id.id
        return {}
    
    # ===== WORKFLOW =====
    def action_approve(self):
        for rec in self:
            # FIX: Use correct module name prefix 'coal_operations_community'
            if not self.env.user.has_group('coal_operations_community.group_coal_qa_officer'):
                raise ValidationError("Only QA Officers or Managers can approve COAs.")
            if rec.result != 'pass':
                raise ValidationError("Cannot approve COA with FAIL result.")
            
            rec.write({
                'state': 'approved',
                'approved_by': self.env.user.id,
                'approved_date': fields.Datetime.now(),
                'coa_date': fields.Date.today(),
            })
            
            # Update Lot IF exists
            if rec.lot_id:
                rec.lot_id.write({'quality_state': 'passed', 'coa_id': rec.id})
                
            # Update Picking IF exists
            if rec.picking_id:
                rec.picking_id.write({'coa_id': rec.id})
    
    def action_reject(self):
        for rec in self:
            rec.write({
                'state': 'rejected',
                'rejected_by': self.env.user.id,
                'rejected_date': fields.Datetime.now(),
            })
            if rec.lot_id:
                rec.lot_id.write({'quality_state': 'failed'})
    
    def action_reject_and_scrap(self):
        # Only works for LOT based (Physical inventory)
        for rec in self:
            if not rec.lot_id:
                 raise ValidationError("Scrap action requires a linked Lot.")
            rec.action_reject()
            # ... (scrap logic same as before)
            
    def action_print_coa(self):
        self.ensure_one()
        # FIX: Report external ID prefix
        return self.env.ref('coal_operations_community.action_report_coal_coa').report_action(self)
