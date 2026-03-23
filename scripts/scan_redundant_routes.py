
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    
    print("Searching for REAL redundant moves (Same MO, Same Product, Same Location Pair)...")
    
    query = """
        SELECT m.id, p.name as mo_name, m.product_id, m.quantity, m.state, 
               sl1.complete_name as src_name, sl2.complete_name as dest_name
        FROM stock_move m
        JOIN mrp_production p ON m.production_id = p.id
        JOIN product_product pp ON m.product_id = pp.id
        JOIN stock_location sl1 ON m.location_id = sl1.id
        JOIN stock_location sl2 ON m.location_dest_id = sl2.id
        WHERE m.production_id IS NOT NULL
        AND m.state != 'cancel'
    """
    cr.execute(query)
    moves = cr.fetchall()
    
    # Analyze: Group by (MO Name, Product ID, Source, Dest)
    signature_map = {}
    
    for m_id, mo_name, p_id, qty, state, src, dest in moves:
        key = (mo_name, p_id, src, dest)
        if key not in signature_map:
            signature_map[key] = []
        signature_map[key].append({
            'id': m_id,
            'qty': qty,
            'state': state
        })
    
    found_duplicates = False
    for key, moves_list in signature_map.items():
        if len(moves_list) > 1:
            found_duplicates = True
            mo_name, p_id, src, dest = key
            # Get product name using ORM for readability
            product = env['product.product'].browse(p_id)
            print(f"\nREDUNDANT MOVES FOUND:")
            print(f"  MO: {mo_name}")
            print(f"  Product: {product.display_name}")
            print(f"  Route: {src} -> {dest}")
            for m in moves_list:
                print(f"    - Move ID: {m['id']} | Qty: {m['qty']} | State: {m['state']}")
                
    if not found_duplicates:
        print("No redundant moves found.")
    else:
        print("\nSUMMARY: Scan complete. Redundant moves identified.")
