
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    
    mo = env['mrp.production'].search([('name', '=', 'WH/MO/00171')], limit=1)
    coarse = env['product.product'].search([('default_code', '=', 'GRADE-A-COARSE')], limit=1)
    fine = env['product.product'].search([('default_code', '=', 'GRADE-A-FINE')], limit=1)
    reject = env['product.product'].search([('default_code', 'ilike', 'REJECT')], limit=1)
    
    # ====================================================================
    # FIX 1: COARSE - Move 1190 has 3 lines of 12=36, keep 1 line of 12
    # ====================================================================
    print("=== FIXING COARSE (Move 1190) ===")
    cr.execute("DELETE FROM stock_move_line WHERE id IN (511, 519)")
    print("  Deleted duplicate move lines 511, 519")
    cr.execute("UPDATE stock_move SET quantity = 12.0, product_uom_qty = 12.0 WHERE id = 1190")
    print("  Updated move 1190: qty=12")
    
    # Fix quant: QC Quarantine Coarse (24 -> 0, since 12 produced and 12 already FGR'd)
    cr.execute("""
        UPDATE stock_quant SET quantity = 0.0 
        WHERE product_id = %s AND location_id = (
            SELECT id FROM stock_location WHERE complete_name LIKE '%%QC%%Grade A Coarse' LIMIT 1
        ) AND lot_id = (
            SELECT id FROM stock_lot WHERE name = 'GRADE-A-COARSE-WH-MO-00171-01' LIMIT 1
        )
    """, (coarse.id,))
    print("  Fixed QC quarantine quant -> 0")
    
    # Fix Production quant (-36 -> -12)
    cr.execute("""
        UPDATE stock_quant SET quantity = -12.0 
        WHERE product_id = %s AND location_id = (
            SELECT id FROM stock_location WHERE name = 'Production' AND usage = 'production' LIMIT 1
        ) AND lot_id = (
            SELECT id FROM stock_lot WHERE name = 'GRADE-A-COARSE-WH-MO-00171-01' LIMIT 1
        )
    """, (coarse.id,))
    print("  Fixed Production quant -> -12")
    
    # ====================================================================
    # FIX 2: FINE - Move 1191 has 2 lines (16+16=32), keep 1 line of 16
    # ====================================================================
    print("\n=== FIXING FINE (Move 1191) ===")
    cr.execute("DELETE FROM stock_move_line WHERE id = 516")
    print("  Deleted duplicate move line 516")
    cr.execute("UPDATE stock_move SET quantity = 16.0, product_uom_qty = 16.0 WHERE id = 1191")
    print("  Updated move 1191: qty=16")
    
    # Remove no-lot quant in QC Fine
    cr.execute("""
        DELETE FROM stock_quant 
        WHERE product_id = %s AND lot_id IS NULL AND location_id = (
            SELECT id FROM stock_location WHERE complete_name LIKE '%%QC%%Grade A Fine' LIMIT 1
        )
    """, (fine.id,))
    print("  Removed no-lot Fine QC quant")
    
    # Remove no-lot quant in Production for Fine
    cr.execute("""
        DELETE FROM stock_quant 
        WHERE product_id = %s AND lot_id IS NULL AND location_id = (
            SELECT id FROM stock_location WHERE name = 'Production' AND usage = 'production' LIMIT 1
        )
    """, (fine.id,))
    print("  Removed no-lot Fine Production quant")
    
    # Fix Production quant for Fine (-32 -> -16)
    cr.execute("""
        UPDATE stock_quant SET quantity = -16.0 
        WHERE product_id = %s AND location_id = (
            SELECT id FROM stock_location WHERE name = 'Production' AND usage = 'production' LIMIT 1
        ) AND lot_id = (
            SELECT id FROM stock_lot WHERE name = 'GRADE-A-FINE-WH-MO-00171-01' LIMIT 1
        )
    """, (fine.id,))
    print("  Fixed Fine Production quant -> -16")
    
    # ====================================================================
    # FIX 3: REJECT - Move 1192 has 2 lines (28+28=56), keep 1 line of 67
    # ====================================================================
    print("\n=== FIXING REJECT (Move 1192) ===")
    cr.execute("DELETE FROM stock_move_line WHERE id = 510")
    print("  Deleted duplicate move line 510")
    cr.execute("UPDATE stock_move_line SET quantity = 67.0 WHERE id = 507")
    print("  Updated move line 507: qty=67")
    cr.execute("UPDATE stock_move SET quantity = 67.0, product_uom_qty = 67.0 WHERE id = 1192")
    print("  Updated move 1192: qty=67")
    
    # Fix Reject quant in QC Quarantine (56 -> 67)
    cr.execute("""
        UPDATE stock_quant SET quantity = 67.0 
        WHERE product_id = %s AND location_id = (
            SELECT id FROM stock_location WHERE complete_name LIKE '%%QC%%Reject' LIMIT 1
        ) AND lot_id = (
            SELECT id FROM stock_lot WHERE name = 'REJECT-WIP-WH-MO-00171-01' LIMIT 1
        )
    """, (reject.id,))
    print("  Fixed Reject QC quant -> 67")
    
    # Fix production quant for reject (-56 -> -67)
    cr.execute("""
        UPDATE stock_quant SET quantity = -67.0 
        WHERE product_id = %s AND location_id = (
            SELECT id FROM stock_location WHERE name = 'Production' AND usage = 'production' LIMIT 1
        ) AND lot_id = (
            SELECT id FROM stock_lot WHERE name = 'REJECT-WIP-WH-MO-00171-01' LIMIT 1
        )
    """, (reject.id,))
    print("  Fixed Reject Production quant -> -67")
    
    # ====================================================================
    # FIX 4: Update MO custom output fields
    # ====================================================================
    print("\n=== FIXING MO CUSTOM OUTPUT FIELDS ===")
    cr.execute("UPDATE mrp_production SET x_output_coarse_qty = 12.0, x_output_fine_qty = 16.0, x_output_reject_qty = 67.0 WHERE id = %s", (mo.id,))
    print("  Updated x_output_coarse_qty=12, x_output_fine_qty=16, x_output_reject_qty=67")
    
    cr.commit()
    print("\n=== ALL CORRECTIONS COMMITTED ===")
    
    # Verify
    env.invalidate_all()
    mo = env['mrp.production'].browse(mo.id)
    print(f"\n=== VERIFICATION ===")
    print(f"MO: {mo.name} | qty_produced: {mo.qty_produced}")
    print("Output Moves:")
    for m in mo.move_finished_ids:
        print(f"  {m.product_id.name}: qty={m.quantity} lines={len(m.move_line_ids)}")
    
    print("\nQuants (MO-171 lots only):")
    for prod in [coarse, fine, reject]:
        quants = env['stock.quant'].search([
            ('product_id', '=', prod.id), 
            ('quantity', '!=', 0),
            '|', ('lot_id.name', 'ilike', 'MO-00171'), ('lot_id', '=', False)
        ])
        for q in quants:
            print(f"  {prod.name}: Loc={q.location_id.display_name} Qty={q.quantity} Lot={q.lot_id.name if q.lot_id else 'None'}")
    
    print("\nMass Balance:")
    raw = sum(m.quantity for m in mo.move_raw_ids if 'Raw Coal' in m.product_id.name)
    coarse_qty = sum(m.quantity for m in mo.move_finished_ids if 'Coarse' in m.product_id.name)
    fine_qty = sum(m.quantity for m in mo.move_finished_ids if 'Fine' in m.product_id.name)
    reject_qty = sum(m.quantity for m in mo.move_finished_ids if 'Reject' in m.product_id.name)
    print(f"  Raw Coal In: {raw}")
    print(f"  Coarse Out: {coarse_qty}")
    print(f"  Fine Out: {fine_qty}")
    print(f"  Reject Out: {reject_qty}")
    print(f"  Total Out: {coarse_qty + fine_qty + reject_qty}")
    print(f"  Balance: {raw - (coarse_qty + fine_qty + reject_qty)}")
