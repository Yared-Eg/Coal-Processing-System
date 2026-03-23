
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    
    # 1. Check what products have REJECT in code or name
    reject_products = env['product.product'].search([
        '|',
        ('default_code', 'ilike', 'REJECT'),
        ('name', 'ilike', 'Reject')
    ])
    print("=== REJECT PRODUCTS ===")
    for p in reject_products:
        print(f"  ID={p.id} | Code={p.default_code} | Name={p.name}")
    
    # 2. Check reject lots with quality_state passed/override
    reject_lots = env['stock.lot'].search([
        ('product_id.default_code', '=', 'REJECT-WIP')
    ])
    print(f"\n=== REJECT LOTS (REJECT-WIP code) === ({len(reject_lots)} total)")
    for lot in reject_lots:
        print(f"  Lot={lot.name} | QC={lot.quality_state} | Qty={lot.product_qty}")
    
    # 3. Check Grade B product
    grade_b = env['product.product'].search([('default_code', '=', 'GRADE-B-COARSE')], limit=1)
    if grade_b:
        print(f"\n=== GRADE B PRODUCT ===")
        print(f"  ID={grade_b.id} | Code={grade_b.default_code} | Name={grade_b.name}")
        
        # Check BoM
        bom = env['mrp.bom'].search([('product_tmpl_id', '=', grade_b.product_tmpl_id.id)], limit=1)
        if bom:
            print(f"  BoM: {bom.display_name}")
            for line in bom.bom_line_ids:
                print(f"    Component: {line.product_id.name} (Code: {line.product_id.default_code})")
            for bp in bom.byproduct_ids:
                print(f"    By-product: {bp.product_id.name} (Code: {bp.product_id.default_code})")
        else:
            print("  No BoM found!")
    else:
        print("\n  Grade B Coarse product NOT FOUND!")
