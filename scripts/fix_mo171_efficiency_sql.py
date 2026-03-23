
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    # Force fix stored fields via SQL for MO/171
    # Total Output = Coarse + Fine (12 + 16 = 28)
    # Yield = (28/95)*100 = 29.47
    # Loss = 95 - (28+67) = 0
    
    cr.execute("""
        UPDATE mrp_production 
        SET x_total_output_weight = 28.0,
            x_yield_percent = 29.47,
            x_process_loss = 0.0
        WHERE name = 'WH/MO/00171'
    """)
    cr.commit()
    print("Database stored fields for MO 171 have been manually corrected via SQL.")
