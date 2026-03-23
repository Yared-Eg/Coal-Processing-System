# -*- coding: utf-8 -*-
from odoo import models, fields

class ProductTemplate(models.Model):
    _inherit = 'product.template'

    # Temporarily disabled to fix system crash. Upgrade module to restore.
    # x_coal_type = fields.Selection([
    #     ('raw', 'Raw Material (Feed)'),
    #     ('clean_coarse', 'Clean Coal - Coarse'),
    #     ('clean_fine', 'Clean Coal - Fine'),
    #     ('reject', 'Reject Material'),
    #     ('other', 'Other'),
    # ], string='Coal Role', help="Explicitly defines the role of this product in Coal Washing (Input vs Output)")
