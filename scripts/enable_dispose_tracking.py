
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    
    # Enable tracking for Dispose Stock (Product 205)
    dispose = env['product.product'].browse(205)
    if dispose.exists():
        print(f"Updating {dispose.name} to track by Lot.")
        # We need to update the template too if it's storable
        dispose.product_tmpl_id.write({'tracking': 'lot'})
    
    # Also ensure it has a proper code if missing
    if not dispose.default_code:
        dispose.write({'default_code': 'DISPOSE'})
    
    cr.commit()
    print("Done.")
