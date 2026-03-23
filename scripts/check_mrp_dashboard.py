
import sys
odoo_path = r"c:\Program Files\Odoo 19.0.20260201\server"
sys.path.append(odoo_path)
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry
odoo.tools.config.parse_config(["-c", r"c:\Program Files\Odoo 19.0.20260201\server\odoo.conf"])
registry = Registry("Coal_pro")
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    # Check pickings types
    pts = env["stock.picking.type"].search([("code", "=", "mrp_operation")])
    print(f"Manufacturing Operation Types found: {len(pts)}")
    for pt in pts:
        print(f"- {pt.name} (ID: {pt.id}): {pt.count_mo_todo} MOs Todo, {pt.count_mo_waiting} Waiting")
    
    # Check MO states
    mos = env["mrp.production"].search([("state", "not in", ["done", "cancel"])])
    print(f"\nActive MOs: {len(mos)}")
    for mo in mos:
        print(f"- {mo.name}: State={mo.state}, QC={mo.x_qc_state}, Product={mo.product_id.name}")
