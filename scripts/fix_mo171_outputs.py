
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
    mo_id = mo.id
    
    coarse = env['product.product'].search([('default_code', '=', 'GRADE-A-COARSE')], limit=1)
    fine = env['product.product'].search([('default_code', '=', 'GRADE-A-FINE')], limit=1)
    reject = env['product.product'].search([('default_code', 'ilike', 'REJECT')], limit=1)
    
    # ====================================================================
    # FIX 1: COARSE - Move 1190 has 3 lines of 12=36, should be 1 line of 12
    # ====================================================================
    print("=== FIXING COARSE (Move 1190) ===")
    # Delete the 2 extra move lines (keep line 508, delete 511 and 519)
    cr.execute("DELETE FROM stock_move_line WHERE id IN (511, 519)")
    print("  Deleted duplicate move lines 511, 519")
    
    # Update the move quantity from 36 to 12
    cr.execute("UPDATE stock_move SET quantity = 12.0, product_uom_qty = 12.0 WHERE id = 1190")
    print("  Updated move 1190: qty=12")
    
    # Fix quant: QC Quarantine Coarse should be 0 (12 produced, 12 already moved to stock by FGR)
    # Currently shows 24 in QC quarantine because of the extra move lines
    # Find quant for this lot in QC quarantine
    cr.execute("""
        SELECT id, quantity FROM stock_quant 
        WHERE product_id = %s AND location_id = (
            SELECT id FROM stock_location WHERE complete_name LIKE '%%QC%%Grade A Coarse' LIMIT 1
        ) AND lot_id = (
            SELECT id FROM stock_lot WHERE name = 'GRADE-A-COARSE-WH-MO-00171-01' LIMIT 1
        )
    """, (coarse.id,))
    qc_quant = cr.fetchone()
    if qc_quant:
        # Should be 0: 12 produced - 12 moved by FGR = 0
        cr.execute("UPDATE stock_quant SET quantity = 0.0 WHERE id = %s", (qc_quant[0],))
        print(f"  Fixed QC quarantine quant {qc_quant[0]}: {qc_quant[1]} -> 0.0")
    
    # Fix Production quant (virtual): should be -12 not -36
    cr.execute("""
        SELECT id, quantity FROM stock_quant 
        WHERE product_id = %s AND location_id = (
            SELECT id FROM stock_location WHERE name = 'Production' AND usage = 'production' LIMIT 1
        ) AND lot_id = (
            SELECT id FROM stock_lot WHERE name = 'GRADE-A-COARSE-WH-MO-00171-01' LIMIT 1
        )
    """, (coarse.id,))
    prod_quant = cr.fetchone()
    if prod_quant:
        cr.execute("UPDATE stock_quant SET quantity = -12.0 WHERE id = %s", (prod_quant[0],))
        print(f"  Fixed Production quant {prod_quant[0]}: {prod_quant[1]} -> -12.0")
    
    # ====================================================================
    # FIX 2: FINE - Move 1191 has 2 lines (16+16=32), should be 1 line of 16
    # ====================================================================
    print("\n=== FIXING FINE (Move 1191) ===")
    # Delete extra line 516 (the one with no lot)
    cr.execute("DELETE FROM stock_move_line WHERE id = 516")
    print("  Deleted duplicate move line 516")
    
    # Update move quantity from 32 to 16
    cr.execute("UPDATE stock_move SET quantity = 16.0, product_uom_qty = 16.0 WHERE id = 1191")
    print("  Updated move 1191: qty=16")
    
    # Fix quant: QC Quarantine Fine for MO-171 lot should be 0 (16 produced, will be moved by FGR)
    # Actually let's check - the FGR for fine (WH/FGR/00051) has already moved it
    cr.execute("""
        SELECT id, quantity, lot_id FROM stock_quant 
        WHERE product_id = %s AND location_id = (
            SELECT id FROM stock_location WHERE complete_name LIKE '%%QC%%Grade A Fine' LIMIT 1
        )
    """, (fine.id,))
    fine_qc_quants = cr.fetchall()
    for fq in fine_qc_quants:
        # Get lot name
        cr.execute("SELECT name FROM stock_lot WHERE id = %s", (fq[1],)) if fq[2] else None
        lot_name = ''
        if fq[2]:
            cr.execute("SELECT name FROM stock_lot WHERE id = %s", (fq[2],))
            lot_row = cr.fetchone()
            lot_name = lot_row[0] if lot_row else 'Unknown'
        print(f"  Fine QC quant {fq[0]}: qty={fq[1]} lot={lot_name or 'None'}")
    
    # Remove the no-lot quant (16 tons from the deleted duplicate line)
    cr.execute("""
        DELETE FROM stock_quant 
        WHERE product_id = %s AND lot_id IS NULL AND location_id = (
            SELECT id FROM stock_location WHERE complete_name LIKE '%%QC%%Grade A Fine' LIMIT 1
        )
    """, (fine.id,))
    print("  Removed no-lot Fine QC quant")
    
    # Also remove the no-lot Production quant for Fine
    cr.execute("""
        DELETE FROM stock_quant 
        WHERE product_id = %s AND lot_id IS NULL AND location_id = (
            SELECT id FROM stock_location WHERE name = 'Production' AND usage = 'production' LIMIT 1
        )
    """, (fine.id,))
    print("  Removed no-lot Fine Production quant")
    
    # Fix Production quant for Fine (should be -16 not -32)
    cr.execute("""
        SELECT id, quantity FROM stock_quant 
        WHERE product_id = %s AND location_id = (
            SELECT id FROM stock_location WHERE name = 'Production' AND usage = 'production' LIMIT 1
        ) AND lot_id = (
            SELECT id FROM stock_lot WHERE name = 'GRADE-A-FINE-WH-MO-00171-01' LIMIT 1
        )
    """, (fine.id,))
    fine_prod_quant = cr.fetchone()
    if fine_prod_quant:
        cr.execute("UPDATE stock_quant SET quantity = -16.0 WHERE id = %s", (fine_prod_quant[0],))
        print(f"  Fixed Fine Production quant {fine_prod_quant[0]}: {fine_prod_quant[1]} -> -16.0")
    
    # ====================================================================
    # FIX 3: REJECT - Move 1192 has 2 lines (28+28=56), should be 1 line of 67
    # ====================================================================
    print("\n=== FIXING REJECT (Move 1192) ===")
    # Delete extra line 510
    cr.execute("DELETE FROM stock_move_line WHERE id = 510")
    print("  Deleted duplicate move line 510")
    
    # Update remaining line 507 to 67
    cr.execute("UPDATE stock_move_line SET quantity = 67.0 WHERE id = 507")
    print("  Updated move line 507: qty=67")
    
    # Update the move quantity from 56 to 67
    cr.execute("UPDATE stock_move SET quantity = 67.0, product_uom_qty = 67.0 WHERE id = 1192")
    print("  Updated move 1192: qty=67")
    
    # Fix Reject quant in QC Quarantine (currently 56, should be 67)
    cr.execute("""
        SELECT id, quantity FROM stock_quant 
        WHERE product_id = %s AND location_id = (
            SELECT id FROM stock_location WHERE complete_name LIKE '%%QC%%Reject' LIMIT 1
        ) AND lot_id = (
            SELECT id FROM stock_lot WHERE name = 'REJECT-WIP-WH-MO-00171-01' LIMIT 1
        )
    """, (reject.id,))
    rej_quant = cr.fetchone()
    if rej_quant:
        cr.execute("UPDATE stock_quant SET quantity = 67.0 WHERE id = %s", (rej_quant[0],))
        print(f"  Fixed Reject QC quant {rej_quant[0]}: {rej_quant[1]} -> 67.0")
    
    # Fix production quant for reject
    cr.execute("""
        SELECT id, quantity FROM stock_quant 
        WHERE product_id = %s AND location_id = (
            SELECT id FROM stock_location WHERE name = 'Production' AND usage = 'production' LIMIT 1
        ) AND lot_id = (
            SELECT id FROM stock_lot WHERE name = 'REJECT-WIP-WH-MO-00171-01' LIMIT 1
        )
    """, (reject.id,))
    rej_prod_quant = cr.fetchone()
    if rej_prod_quant:
        cr.execute("UPDATE stock_quant SET quantity = -67.0 WHERE id = %s", (rej_prod_quant[0],))
        print(f"  Fixed Reject Production quant {rej_prod_quant[0]}: {rej_prod_quant[1]} -> -67.0")
    
    # ====================================================================
    # FIX 4: Update MO qty_produced
    # ====================================================================
    print("\n=== FIXING MO qty_produced ===")
    cr.execute("UPDATE mrp_production SET qty_produced = 12.0 WHERE id = %s", (mo_id,))
    print(f"  Updated MO qty_produced: 48 -> 12 (main product is Coarse)")
    
    cr.commit()
    print("\n=== ALL CORRECTIONS COMMITTED ===")
    
    # ====================================================================
    # VERIFY
    # ====================================================================
    env.invalidate_all()
    mo = env['mrp.production'].browse(mo_id)
    print(f"\n=== VERIFICATION ===")
    print(f"MO: {mo.name} | qty_produced: {mo.qty_produced}")
    print("Output Moves:")
    for m in mo.move_finished_ids:
        print(f"  {m.product_id.name}: qty={m.quantity}")
    
    print("\nQuants AFTER fix:")
    for prod in [coarse, fine, reject]:
        quants = env['stock.quant'].search([('product_id', '=', prod.id), ('quantity', '!=', 0)])
        for q in quants:
            print(f"  {prod.name}: Loc={q.location_id.display_name} Qty={q.quantity} Lot={q.lot_id.name if q.lot_id else 'None'}")
