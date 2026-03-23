
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

def check_legacy_model():
    odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
    registry = Registry('Coal_pro')
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # Check if the custom model still has any records
        try:
            legacy_count = env['coal.finished.receipt'].search_count([])
            print(f"Legacy model 'coal.finished.receipt' still has {legacy_count} records.")
        except:
            print("Legacy model 'coal.finished.receipt' not found or inaccessible.")

if __name__ == "__main__":
    check_legacy_model()
