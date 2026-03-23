# -*- coding: utf-8 -*-
from odoo import models, fields

class ResCompany(models.Model):
    _inherit = 'res.company'

    # Temporarily disabled to fix 500 error
    # coal_raw_product_id = fields.Many2one('product.product', string='Coal Feed Product (Raw)')
    # coal_reject_product_id = fields.Many2one('product.product', string='Reject Product (WIP)')
    
    # coal_coarse_product_id = fields.Many2one('product.product', string='Generic Coarse Product')
    # coal_fine_product_id = fields.Many2one('product.product', string='Generic Fine Product')
    
    # coal_quarantine_location_id = fields.Many2one('stock.location', string='Quarantine Location')
    # coal_stock_location_id = fields.Many2one('stock.location', string='Clean Coal Stock Location')

class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    # Temporarily commented out to fix 500 error.
    # coal_raw_product_id = fields.Many2one(
    #     'product.product', 
    #     related='company_id.coal_raw_product_id', 
    #     readonly=False,
    #     string="Raw Coal (Feed)",
    #     help="The product used as input for washing (e.g., RAW-COAL)."
    # )
    # coal_reject_product_id = fields.Many2one(
    #     'product.product', 
    #     related='company_id.coal_reject_product_id', 
    #     readonly=False,
    #     string="Reject (WIP)",
    #     help="The product used for generated rejects (e.g., REJECT-WIP)."
    # )
    
    # coal_quarantine_location_id = fields.Many2one(
    #     'stock.location',
    #     related='company_id.coal_quarantine_location_id',
    #     readonly=False,
    #     string="Quarantine Location"
    # )
