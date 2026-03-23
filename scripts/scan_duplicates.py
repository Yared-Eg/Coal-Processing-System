
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    
    print("Searching for duplicate Production -> Quarantine moves...")
    
    # 1. Find all finished moves from Production to a Quarantine area
    # Note: Quarantine areas usually start with 'WH/Stock/FG Quarantine' or are under that parent.
    query = """
        SELECT m.id, m.production_id, p.name, m.product_id, pt.name as product_name, m.quantity, m.state, m.location_dest_id
        FROM stock_move m
        JOIN mrp_production p ON m.production_id = p.id
        JOIN product_product pp ON m.product_id = pp.id
        JOIN product_template pt ON pp.product_tmpl_id = pt.id
        JOIN stock_location sl ON m.location_dest_id = sl.id
        WHERE m.production_id IS NOT NULL
        AND m.state != 'cancel'
        AND (sl.complete_name ILIKE '%Quarantine%' OR sl.complete_name ILIKE '%QC%')
    """
    cr.execute(query)
    moves = cr.fetchall()
    
    # Analyze for duplicates: Same MO + Same Product + Same Destination
    mo_product_dest_map = {}
    duplicates = []
    
    for m_id, mo_id, mo_name, p_id, p_name, qty, state, dest_id in moves:
        key = (mo_id, p_id, dest_id)
        if key not in mo_product_dest_map:
            mo_product_dest_map[key] = []
        mo_product_dest_map[key].append({
            'id': m_id,
            'mo_name': mo_name,
            'p_name': p_name,
            'qty': qty,
            'state': state
        })
    
    found_any = False
    for key, moves_list in mo_product_dest_map.items():
        if len(moves_list) > 1:
            found_any = True
            print(f"\nDuplicate found for MO {moves_list[0]['mo_name']} and Product {moves_list[0]['p_name']}:")
            for m in moves_list:
                print(f"  - Move ID: {m['id']} | Qty: {m['qty']} | State: {m['state']}")
    
    if not found_any:
        print("No duplicate Production -> Quarantine moves found in the system.")
    else:
        print("\nSUMMARY: Scan complete. Duplicates identified.")
