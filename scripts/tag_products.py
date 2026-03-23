"""
ONE-TIME MIGRATION: Tag existing hardcoded products with new 'Coal Type' field
This removes dependence on fragile product names/codes for future logic.
"""
import sys
sys.path.append(r"c:\Program Files\Odoo 19.0.20260201\server")

import odoo
import odoo.tools.config
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

def tag_products():
    conf_path = r"c:\Program Files\Odoo 19.0.20260201\server\odoo.conf"
    db_name = "Coal_pro"
    
    odoo.tools.config.parse_config(['-c', conf_path])
    registry = Registry.new(db_name)
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        print("=" * 60)
        print("TAGGING EXISTING PRODUCTS")
        print("=" * 60)
        
        # Mapping: Code/Name pattern -> Coal Type
        # Order matters! Specific first.
        patterns = [
            (['RAW-COAL', 'ROM-COAL'], 'raw'),
            (['REJECT'], 'reject'),
            (['COARSE', 'GRADE-A-COARSE', 'GRADE-B-COARSE'], 'clean_coarse'),
            (['FINE', 'GRADE-A-FINE', 'GRADE-B-FINE'], 'clean_fine'),
        ]
        
        updated_count = 0
        
        products = env['product.template'].search([])
        for p in products:
            code = (p.default_code or '').upper()
            name = (p.name or '').upper()
            
            new_type = False
            
            for keys, type_val in patterns:
                # Check code match
                if code in keys:
                    new_type = type_val
                    break
                # Check substring match if explicit code failed
                for k in keys:
                    if k in code or k in name:
                        new_type = type_val
                        break
                if new_type: break
            
            if new_type:
                # Only update if not already set (or force update if you prefer)
                if p.x_coal_type != new_type:
                    p.write({'x_coal_type': new_type})
                    print(f"  [UPDATED] {p.name} ({code}) -> {new_type}")
                    updated_count += 1
                else:
                    print(f"  [SKIP] {p.name} already set to {new_type}")
            else:
                if p.x_coal_type:
                     print(f"  [OK] {p.name} has custom type {p.x_coal_type}")
                else:
                     pass # Normal product
        
        print(f"\nTotal products updated: {updated_count}")
        cr.commit()

if __name__ == '__main__':
    tag_products()
