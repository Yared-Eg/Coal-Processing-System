import sys
import os

# Add Odoo server paths
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server\odoo\addons')

import odoo
import odoo.tools.config
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

# Configuration
DB_NAME = 'Coal_pro'
CONF_PATH = r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'

def force_register_fields():
    odoo.tools.config.parse_config(['-c', CONF_PATH])
    registry = Registry.new(DB_NAME)
    
    with registry.cursor() as cr:
        print("--- Force Registering x_sample_collected ---")
        
        # 1. Add column to database (SQL)
        cr.execute("""
            SELECT column_name FROM information_schema.columns 
            WHERE table_name = 'stock_picking' AND column_name = 'x_sample_collected'
        """)
        if not cr.fetchone():
            cr.execute("ALTER TABLE stock_picking ADD COLUMN x_sample_collected BOOLEAN DEFAULT FALSE")
            print("  + Added column x_sample_collected to stock_picking table")
        else:
            print("  = Column x_sample_collected already exists")
            
        # 2. Register field in ir.model.fields
        cr.execute("SELECT id FROM ir_model WHERE model = 'stock.picking' LIMIT 1")
        model_id = cr.fetchone()[0]
        
        cr.execute("SELECT id FROM ir_model_fields WHERE model_id = %s AND name = 'x_sample_collected'", (model_id,))
        if not cr.fetchone():
            cr.execute("""
                INSERT INTO ir_model_fields (model_id, name, field_description, ttype, state, store, readonly, copied)
                VALUES (%s, 'x_sample_collected', 'Sample Collected', 'boolean', 'base', true, false, false)
            """, (model_id,))
            print("  + Registered x_sample_collected in ir.model.fields")
        else:
            print("  = Field x_sample_collected already registered")
            
        cr.commit()
        print("--- Registration Finished ---")

if __name__ == "__main__":
    force_register_fields()
