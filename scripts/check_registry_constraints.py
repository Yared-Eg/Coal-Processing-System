
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    
    model = env['coal.lab.analysis']
    field = model._fields.get('fgr_id')
    if field:
        print(f"Model ID: {model._name} | Field: fgr_id")
        print(f"  Comodel: {field.comodel_name}")
        print(f"  OnDelete (Registry): {getattr(field, 'ondelete', 'Not set')}")
        
    # Check coal.sample too
    sample_model = env['coal.sample']
    for fname, f in sample_model._fields.items():
        if f.type == 'many2one':
            print(f"Sample Field: {fname} | Comodel: {f.comodel_name} | OnDelete: {getattr(f, 'ondelete', 'Not set')}")

    # Check database constraints again for ANY restricted Many2one in coal_lab_analysis
    cr.execute("""
        SELECT
            conname AS constraint_name,
            confrelid::regclass AS referenced_table,
            af.attname AS referencing_column,
            confdeltype
        FROM pg_constraint c
        JOIN pg_attribute af ON af.attrelid = c.conrelid AND af.attnum = ANY(c.conkey)
        WHERE c.conrelid = 'coal_lab_analysis'::regclass 
    """)
    constraints = cr.fetchall()
    print("\nDB Constraints for coal_lab_analysis:")
    for con in constraints:
        print(f"  {con[0]} | Column: {con[2]} | Points To: {con[1]} | OnDelete: {con[3]}")

    # Check for coal_sample as well
    cr.execute("""
        SELECT
            conname AS constraint_name,
            confrelid::regclass AS referenced_table,
            af.attname AS referencing_column,
            confdeltype
        FROM pg_constraint c
        JOIN pg_attribute af ON af.attrelid = c.conrelid AND af.attnum = ANY(c.conkey)
        WHERE c.conrelid = 'coal_sample'::regclass 
    """)
    constraints_sample = cr.fetchall()
    print("\nDB Constraints for coal_sample:")
    for con in constraints_sample:
        print(f"  {con[0]} | Column: {con[2]} | Points To: {con[1]} | OnDelete: {con[3]}")

