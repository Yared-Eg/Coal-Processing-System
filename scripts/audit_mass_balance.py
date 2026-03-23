
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    
    print("--- Scanning for Mass Balance Violations (Output > Input) ---")
    
    # We use SQL directly to avoid triggering the ValidationError in the ORM 'search'
    # Checking for: Coarse + Fine > Input
    query = """
        SELECT id, name, x_input_weight, x_output_coarse_qty, x_output_fine_qty
        FROM mrp_production
        WHERE x_input_weight < (x_output_coarse_qty + x_output_fine_qty) - 0.001
    """
    cr.execute(query)
    offenders = cr.fetchall()
    
    if not offenders:
        print("OK: No violations found. Your data is clean.")
    else:
        print(f"ALERT: Found {len(offenders)} Manufacturing Orders violating the mass balance rule:")
        print("-" * 60)
        for row in offenders:
            mo_id, name, input_wt, coarse, fine = row
            total_out = coarse + fine
            diff = total_out - input_wt
            print(f"MO: {name} (ID: {mo_id})")
            print(f"  Input:  {input_wt:>8.3f} MT")
            print(f"  Output: {total_out:>8.3f} MT (Coarse: {coarse}, Fine: {fine})")
            print(f"  SURPLUS: {diff:>8.3f} MT (Violation!)")
            print("-" * 60)
        
        print("\nACTION REQUIRED:")
        print("You must fix or delete these records before upgrading the module.")
        print("Otherwise, the new 'Mass Balance Guard' will block the module load.")
