
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    cr.execute("DELETE FROM stock_move_line WHERE move_id = 1316")
    cr.execute("DELETE FROM stock_move WHERE id = 1316")
    cr.commit()
    print("Phantom Fine move 1316 (1.0 MT) removed from MO/175.")
