
import sys
import logging
odoo_path = r'c:\Program Files\Odoo 19.0.20260201\server'
sys.path.append(odoo_path)

import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

config_file = r'c:\Program Files\Odoo 19.0.20260201\server\odoo.conf'
odoo.tools.config.parse_config(['-c', config_file])

db_name = 'Coal_pro'
registry = Registry(db_name)

def list_users_and_roles(env):
    users = env['res.users'].search([('active', '=', True)], order="name")
    
    # Detect the correct groups field name
    groups_field = 'groups_id' if 'groups_id' in env['res.users']._fields else 'group_ids'
    
    print(f"\n{'Name':<35} | {'Login':<25} | {'Roles / Groups'}")
    print("-" * 120)
    
    for u in users:
        user_groups = getattr(u, groups_field)
        # Just grab names of groups that sound important
        group_names = []
        for g in user_groups:
            name = g.name
            if any(x in name for x in ['Coal', 'Manufacturing', 'Inventory', 'Admin', 'User', 'Quality', 'Manager']):
                group_names.append(name)
                
        roles_str = ", ".join(sorted(list(set(group_names)))) if group_names else "Basic Access"
        print(f"{u.name:<35} | {u.login:<25} | {roles_str[:60]}...")

with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    list_users_and_roles(env)
