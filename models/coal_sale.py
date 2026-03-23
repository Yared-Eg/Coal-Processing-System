# -*- coding: utf-8 -*-
from odoo import models, fields, api, _


class SaleOrder(models.Model):
    """Extend Sale Order with Coal Quality Specifications"""
    _inherit = 'sale.order'

    # ============================================
    # QUALITY SPECIFICATION FIELDS
    # ============================================
    transaction_type = fields.Selection([
        ('spot', 'Spot Sale'),
        ('contract', 'Contract Sale'),
        ('tender', 'Tender/Bid'),
        ('export', 'Export Sale'),
    ], string='Transaction Type', default='spot', tracking=True)
    
    agreement_ref = fields.Char(
        string='Agreement Reference',
        help='Contract or Agreement reference number'
    )
    
    # Quality Specifications (As-Received Basis) - Sales Commitments
    gcv_guaranteed = fields.Float(
        string='GCV Guaranteed (kcal/kg)',
        digits=(10, 2),
        help='Minimum guaranteed Gross Calorific Value. As-Received basis.'
    )
    gcv_typical = fields.Float(
        string='GCV Typical (kcal/kg)',
        digits=(10, 2),
        help='Typical expected GCV value'
    )
    ash_guaranteed = fields.Float(
        string='Ash Guaranteed Max (%)',
        digits=(10, 2),
        help='Maximum guaranteed ash content percentage'
    )
    moisture_guaranteed = fields.Float(
        string='Moisture Guaranteed Max (%)',
        digits=(10, 2),
        help='Maximum guaranteed total moisture percentage'
    )
    volatile_guaranteed = fields.Float(
        string='Volatile Guaranteed Max (%)',
        digits=(10, 2),
        help='Maximum guaranteed volatile matter percentage'
    )
    sulfur_guaranteed = fields.Float(
        string='Sulfur Guaranteed Max (%)',
        digits=(10, 2),
        help='Maximum guaranteed total sulfur percentage'
    )
    top_size_guaranteed = fields.Float(
        string='Top Size Guaranteed (mm)',
        digits=(10, 2),
        help='Maximum guaranteed nominal top size in millimeters'
    )
    
    # Rejection Limits
    gcv_rejection = fields.Float(
        string='GCV Rejection Limit',
        digits=(10, 2),
        help='Minimum GCV - below this customer can reject shipment'
    )
    ash_rejection = fields.Float(
        string='Ash Rejection Limit (%)',
        digits=(10, 2),
        help='Maximum ash - above this customer can reject shipment'
    )
    
    # Lab & Testing
    lab_authority = fields.Selection([
        ('seller', 'Seller Lab (Ethiopian Coal)'),
        ('buyer', 'Buyer Lab'),
        ('third_party', 'Third Party Lab'),
        ('joint', 'Joint Sampling'),
    ], string='Lab Authority', default='seller',
       help='Which laboratory results are used for final settlement')
    
    # Delivery Terms
    delivery_location_id = fields.Many2one(
        'stock.location',
        string='Delivery Location',
        domain=[('usage', '=', 'internal')],
        help='Source location for dispatch'
    )
    
    # COA Reference
    coa_ids = fields.One2many(
        'coal.coa',
        'sale_order_id',
        string='Certificates of Analysis'
    )
    coa_count = fields.Integer(
        string='COA Count',
        compute='_compute_coa_count'
    )

    @api.depends('coa_ids')
    def _compute_coa_count(self):
        for order in self:
            order.coa_count = len(order.coa_ids)

    def action_view_coas(self):
        """View related COAs"""
        self.ensure_one()
        action = self.env['ir.actions.actions']._for_xml_id(
            'coal_operations_community.action_coal_coa'
        )
        if self.coa_count == 1:
            action['views'] = [(False, 'form')]
            action['res_id'] = self.coa_ids.id
        else:
            action['domain'] = [('sale_order_id', '=', self.id)]
        return action
        
    # Gate Pass Reference
    gate_pass_ids = fields.One2many(
        'coal.gate.pass',
        'sale_order_id',
        string='Gate Passes'
    )
    gate_pass_count = fields.Integer(
        string='Gate Pass Count',
        compute='_compute_gate_pass_count'
    )

    @api.depends('gate_pass_ids')
    def _compute_gate_pass_count(self):
        for order in self:
            order.gate_pass_count = len(order.gate_pass_ids)

    def action_view_gate_passes(self):
        """View related Gate Passes"""
        self.ensure_one()
        action = self.env['ir.actions.actions']._for_xml_id(
            'coal_operations_community.action_coal_gate_pass'
        )
        if self.gate_pass_count == 1:
            action['views'] = [(False, 'form')]
            action['res_id'] = self.gate_pass_ids.id
        else:
            action['domain'] = [('sale_order_id', '=', self.id)]
        return action


class SaleOrderLine(models.Model):
    """Extend Sale Order Line with quality specs"""
    _inherit = 'sale.order.line'
    
    # Line-level quality specs
    line_gcv_guaranteed = fields.Float(
        string='Line GCV Guaranteed',
        digits=(10, 2),
        help='GCV guarantee for this specific product line'
    )
    line_ash_guaranteed = fields.Float(
        string='Line Ash Max (%)',
        digits=(10, 2)
    )
    line_moisture_guaranteed = fields.Float(
        string='Line Moisture Max (%)',
        digits=(10, 2)
    )
    
    # Grade selection for mixed orders
    coal_grade = fields.Selection([
        ('grade1_coarse', 'Grade 1 Premium - Coarse'),
        ('grade1_fine', 'Grade 1 Premium - Fine'),
        ('grade2_coarse', 'Grade 2 Standard - Coarse'),
        ('grade2_fine', 'Grade 2 Standard - Fine'),
        ('grade_b', 'Grade B Recovered'),
    ], string='Coal Grade')
