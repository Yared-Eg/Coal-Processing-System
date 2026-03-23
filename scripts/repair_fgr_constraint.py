
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    # 1. Drop the old constraint
    print("Dropping old constraint...")
    cr.execute("ALTER TABLE coal_lab_analysis DROP CONSTRAINT IF EXISTS coal_lab_analysis_fgr_id_fkey")
    
    # 2. Update ir_model_fields metadata
    print("Updating ir_model_fields metadata...")
    cr.execute("""
        UPDATE ir_model_fields 
        SET relation = 'stock.picking', on_delete = 'set null'
        WHERE name = 'fgr_id' AND model = 'coal.lab.analysis'
    """)
    
    # 3. Create the new constraint pointing to stock_picking
    # We use SET NULL on delete
    print("Creating new constraint pointing to stock_picking...")
    cr.execute("""
        ALTER TABLE coal_lab_analysis 
        ADD CONSTRAINT coal_lab_analysis_fgr_id_fkey 
        FOREIGN KEY (fgr_id) REFERENCES stock_picking(id) 
        ON DELETE SET NULL
    """)
    
    cr.commit()
    print("Database and metadata successfully repair. fgr_id now correctly points to stock.picking and won't block deletions.")
