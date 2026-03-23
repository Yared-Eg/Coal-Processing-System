
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    
    # Find all approved production labs for Coarse that don't have a validated FGR
    product = env['product.product'].search([('name', 'ilike', 'Clean Coal – Grade A (Coarse)')], limit=1)
    
    labs = env['coal.lab.analysis'].search([
        ('product_id', '=', product.id),
        ('state', '=', 'approved'),
        ('analysis_category', '=', 'production')
    ])
    
    print(f"Checking Approved Labs for {product.name}:")
    for lab in labs:
        # Check if FGR picking exists and its state
        picking = env['stock.picking'].search([
            ('origin', 'ilike', lab.name),
            ('x_is_production_release', '=', True)
        ], limit=1)
        
        print(f"  Lab: {lab.name} | Result: {lab.agreement_result} | Picking: {picking.name if picking else 'NONE'} | State: {picking.state if picking else 'N/A'}")
