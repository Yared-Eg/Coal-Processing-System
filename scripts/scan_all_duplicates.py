
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    
    print("Searching for ALL duplicate finished moves (Any Destination)...")
    
    # Find all finished moves (not canceled)
    query = """
        SELECT m.id, m.production_id, p.name, m.product_id, pt.name as product_name, m.quantity, m.state, m.location_dest_id, sl.complete_name
        FROM stock_move m
        JOIN mrp_production p ON m.production_id = p.id
        JOIN product_product pp ON m.product_id = pp.id
        JOIN product_template pt ON pp.product_tmpl_id = pt.id
        JOIN stock_location sl ON m.location_dest_id = sl.id
        WHERE m.production_id IS NOT NULL
        AND m.state != 'cancel'
    """
    cr.execute(query)
    moves = cr.fetchall()
    
    mo_product_map = {}
    
    for m_id, mo_id, mo_name, p_id, p_name, qty, state, dest_id, dest_name in moves:
        key = (mo_id, p_id)
        if key not in mo_product_map:
            mo_product_map[key] = []
        mo_product_map[key].append({
            'id': m_id,
            'mo_name': mo_name,
            'p_name': p_name,
            'qty': qty,
            'state': state,
            'dest_name': dest_name
        })
    
    found_any = False
    for key, moves_list in mo_product_map.items():
        # Exclude 'Dispose Stock' from duplication check as it might naturally have multiple moves 
        # (though usually one). Actually, let's keep it but just notice it.
        if len(moves_list) > 1:
            # Check if destinations are different - one might be legit (to stock) and others bad (to quarantine)
            # OR both to quarantine.
            found_any = True
            print(f"\nDuplicate found for MO {moves_list[0]['mo_name']} and Product {moves_list[0]['p_name']}:")
            for m in moves_list:
                print(f"  - Move ID: {m['id']} | Qty: {m['qty']} | State: {m['state']} | To: {m['dest_name']}")
    
    if not found_any:
        print("No duplicate finished moves found in the system.")
    else:
        print("\nSUMMARY: Scan complete.")
