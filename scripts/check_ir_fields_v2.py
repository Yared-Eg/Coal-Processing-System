
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    cr.execute("SELECT name, model, relation, on_delete FROM ir_model_fields WHERE name = 'fgr_id' AND model = 'coal.lab.analysis'")
    rows = cr.fetchall()
    print(f"ir_model_fields entries: {rows}")
