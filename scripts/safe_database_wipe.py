import sys
import os

# Add Odoo server paths
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server\odoo\addons')

import logging
import argparse
from odoo import api, fields, models, SUPERUSER_ID
from odoo.service import db

# Configuration
DB_NAME = 'Coal_pro'

def wipe_stock_data(env):
    print("--- Starting Database Wipe ---")
    
    # 1. Reset all Stock Quants (Set physical stock to zero)
    print("Removing all Stock Quants (Current Inventory)...")
    quants = env['stock.quant'].search([])
    quants.sudo().unlink()
    
    # 2. Cancel/Archive existing moves and orders to prevent reference errors
    print("Cancelling pending transfers and production orders...")
    env['mrp.production'].search([('state', 'not in', ['done', 'cancel'])]).write({'state': 'cancel'})
    env['stock.picking'].search([('state', 'not in', ['done', 'cancel'])]).write({'state': 'cancel'})
    
    # 3. Handle Locations
    # We want to keep: 
    # - Virtual Locations (Scrap, Production, etc. - needed for Odoo to function)
    # - Partner Locations
    # - The very top 'Physical Locations' root
    
    print("Archiving existing internal locations...")
    # Find all internal locations that are not the root
    locations = env['stock.location'].search([
        ('usage', '=', 'internal'),
        ('location_id', '!=', False) # Don't archive the very top parent if it's a root
    ])
    
    # We attempt to archive rather than delete to avoid breaking historical audit logs 
    # if any 'Done' transactions exist. 'active=False' removes them from the UI.
    for loc in locations:
        try:
            loc.sudo().write({'active': False})
            print(f"Archived: {loc.complete_name}")
        except Exception as e:
            print(f"Could not archive {loc.name}: {str(e)}")

    # 4. Clear Gates and Samples (Optional but recommended for a 'Clean' start)
    print("Cleaning Gate Passes and Lab Samples...")
    
    for model_name in ['coal.gate.pass', 'coal.sample', 'coal.lab.analysis']:
        model = env[model_name]
        if 'active' in model._fields:
            records = model.search([])
            if records:
                records.write({'active': False})
                print(f"Archived {len(records)} records in {model_name}")
        else:
            print(f"Skipping archive for {model_name} (No 'active' field)")

    print("\n--- Database Cleared! ---")
    print("All stock locations are archived and stock balances are zero.")
    print("You can now go to Inventory -> Configuration -> Locations to create your new structure.")

if __name__ == "__main__":
    # Standard Odoo script boilerplate
    import odoo
    from odoo.modules.registry import Registry
    conf_path = r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'
    odoo.tools.config.parse_config(['-c', conf_path])
    registry = Registry.new(DB_NAME)
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        wipe_stock_data(env)
        cr.commit()
