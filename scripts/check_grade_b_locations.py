
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    
    # Check all relevant stock locations
    locs = env['stock.location'].search([
        '|', '|', '|',
        ('name', 'ilike', 'quarantine'),
        ('name', 'ilike', 'grade'),
        ('name', 'ilike', 'reject'),
        ('name', 'ilike', 'finished'),
    ], order='complete_name')
    
    print("=== RELEVANT STOCK LOCATIONS ===")
    for loc in locs:
        print(f"  ID={loc.id:4d} | Active={loc.active} | Usage={loc.usage:10s} | Path={loc.complete_name}")
    
    # Check the _get_coal_output_location method
    print("\n=== GRADE B PRODUCT ROUTING CHECK ===")
    grade_b_coarse = env['product.product'].search([('default_code', '=', 'GRADE-B-COARSE')], limit=1)
    grade_b_fine = env['product.product'].search([('default_code', '=', 'GRADE-B-FINE')], limit=1)
    reject_wip = env['product.product'].search([('default_code', '=', 'REJECT-WIP')], limit=1)
    
    # Simulate what _get_coal_output_location returns
    mo = env['mrp.production'].new({})  # Temp record
    for product in [grade_b_coarse, grade_b_fine, reject_wip]:
        if product:
            loc = mo._get_coal_output_location(product)
            print(f"  {product.name} ({product.default_code}) -> {loc.complete_name if loc else 'NO LOCATION FOUND'}")
