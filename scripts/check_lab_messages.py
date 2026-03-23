
import os
import sys

# Add Odoo paths
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

def check_lab_messages():
    # Load config
    conf_path = r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'
    odoo.tools.config.parse_config(['-c', conf_path])
    
    registry = Registry('Coal_pro')
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        lab = env['coal.lab.analysis'].search([('name', '=', 'LAB/00085')], limit=1)
        if not lab:
            print("FAILURE: Lab record LAB/00085 not found.")
            return

        print(f"MESSAGES FOR {lab.name}:")
        messages = env['mail.message'].search([('model', '=', 'coal.lab.analysis'), ('res_id', '=', lab.id)], order='id desc')
        for m in messages:
            print(f"[{m.date}] {m.author_id.name}: {m.subject or ''} {m.body[:200]}")

if __name__ == "__main__":
    check_lab_messages()
