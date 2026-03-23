# -*- coding: utf-8 -*-
from odoo import models, fields, api

class CoalQualitySpec(models.Model):
    """Coal Quality Specifications for products"""
    _name = 'coal.quality.spec'
    _description = 'Coal Quality Specification'
    _order = 'product_id, parameter'

    name = fields.Char(string='Specification Name', required=True)
    product_id = fields.Many2one('product.template', string='Product', required=True, ondelete='cascade')
    
    parameter = fields.Selection([
        ('gcv', 'Gross Calorific Value (GCV)'),
        ('ash', 'Ash Content'),
        ('moisture', 'Total Moisture'),
        ('volatile', 'Volatile Matter'),
        ('sulfur', 'Total Sulfur'),
        ('topsize', 'Nominal Top Size'),
        ('other', 'Other'),
    ], string='Parameter', required=True)
    
    unit = fields.Char(string='Unit', required=True)
    min_value = fields.Float(string='Minimum Value', digits=(10, 2))
    max_value = fields.Float(string='Maximum Value', digits=(10, 2))
    target_value = fields.Float(string='Target Value', digits=(10, 2))
    
    analysis_basis = fields.Selection([
        ('ar', 'As-Received (AR)'),
        ('adb', 'Air-Dried Basis (ADB)'),
        ('db', 'Dry Basis (DB)'),
        ('daf', 'Dry Ash-Free (DAF)'),
    ], string='Analysis Basis', default='ar')
    
    is_gate_spec = fields.Boolean(string='Gate Specification', help='Used for intake acceptance')
    is_sale_spec = fields.Boolean(string='Sale Specification', help='Used for sale/certification')
    is_informational = fields.Boolean(string='Informational Only', help='For tracking only, not enforced')
    
    notes = fields.Text(string='Notes')
    active = fields.Boolean(default=True)

    def name_get(self):
        result = []
        for rec in self:
            name = f"{rec.product_id.name} - {rec.get_parameter_display()}"
            result.append((rec.id, name))
        return result

    def get_parameter_display(self):
        """Get display name for parameter"""
        param_dict = dict(self._fields['parameter'].selection)
        return param_dict.get(self.parameter, self.parameter)

    def check_value(self, value):
        """Check if a value meets this specification"""
        self.ensure_one()
        if self.is_informational:
            return True, "Informational only"
        
        if self.min_value and value < self.min_value:
            return False, f"{self.get_parameter_display()} ({value}) below minimum ({self.min_value})"
        
        if self.max_value and value > self.max_value:
            return False, f"{self.get_parameter_display()} ({value}) exceeds maximum ({self.max_value})"
        
        return True, "Within specification"


class CoalQualityResult(models.Model):
    """Actual quality test results"""
    _name = 'coal.quality.result'
    _description = 'Coal Quality Test Result'
    _order = 'test_date desc'

    name = fields.Char(string='Result Reference', required=True, default=lambda self: 'New')
    lot_id = fields.Many2one('stock.lot', string='Lot/Batch', required=True)
    product_id = fields.Many2one('product.template', string='Product', related='lot_id.product_id.product_tmpl_id', store=True)
    
    test_date = fields.Datetime(string='Test Date', default=fields.Datetime.now, required=True)
    tested_by = fields.Many2one('res.users', string='Tested By', default=lambda self: self.env.user)
    
    # Quality Parameters
    gcv = fields.Float(string='GCV (kcal/kg)', digits=(10, 2))
    ash_content = fields.Float(string='Ash Content (%)', digits=(10, 2))
    moisture = fields.Float(string='Total Moisture (%)', digits=(10, 2))
    volatile_matter = fields.Float(string='Volatile Matter (%)', digits=(10, 2))
    sulfur = fields.Float(string='Total Sulfur (%)', digits=(10, 2))
    top_size = fields.Float(string='Top Size (mm)', digits=(10, 2))
    
    # Status
    state = fields.Selection([
        ('draft', 'Draft'),
        ('tested', 'Tested'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ], string='Status', default='draft')
    
    overall_result = fields.Selection([
        ('pass', 'PASS'),
        ('fail', 'FAIL'),
        ('pending', 'Pending'),
    ], string='Overall Result', compute='_compute_overall_result', store=True)
    
    notes = fields.Text(string='Notes')
    sample_id = fields.Many2one('coal.sample', string='Sample Reference')

    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code('coal.quality.result') or 'New'
        return super().create(vals)

    @api.depends('gcv', 'ash_content', 'moisture', 'volatile_matter', 'sulfur', 'top_size', 'product_id')
    def _compute_overall_result(self):
        for record in self:
            if not record.product_id:
                record.overall_result = 'pending'
                continue
            
            specs = self.env['coal.quality.spec'].search([('product_id', '=', record.product_id.id)])
            if not specs:
                record.overall_result = 'pending'
                continue
            
            all_pass = True
            for spec in specs:
                if spec.is_informational:
                    continue
                
                # Get the corresponding value
                value = 0
                if spec.parameter == 'gcv':
                    value = record.gcv
                elif spec.parameter == 'ash':
                    value = record.ash_content
                elif spec.parameter == 'moisture':
                    value = record.moisture
                elif spec.parameter == 'volatile':
                    value = record.volatile_matter
                elif spec.parameter == 'sulfur':
                    value = record.sulfur
                elif spec.parameter == 'topsize':
                    value = record.top_size
                
                if value:
                    passed, msg = spec.check_value(value)
                    if not passed:
                        all_pass = False
                        break
            
            record.overall_result = 'pass' if all_pass else 'fail'

    def action_approve(self):
        self.write({'state': 'approved'})

    def action_reject(self):
        self.write({'state': 'rejected'})
