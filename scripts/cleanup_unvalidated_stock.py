# -*- coding: utf-8 -*-
import logging
from odoo import api, fields, models, SUPERUSER_ID

_logger = logging.getLogger(__name__)

def cleanup_unvalidated_stock(env):
    """
    Identifies and removes stock in Clean Coal locations that did not arrive 
    via a Weighbridge-validated Picking (FGR).
    """
    # 1. Target Locations
    location_names = [
        'Clean Coal – Grade A (Coarse)',
        'Clean Coal – Grade A (Fine)',
        'Clean Coal – Grade B (Coarse)',
        'Clean Coal – Grade B (Fine)'
    ]
    
    locations = env['stock.location'].search([
        ('name', 'in', location_names),
        ('usage', '=', 'internal')
    ])
    
    if not locations:
        print("❌ No Clean Coal locations found for cleanup.")
        return

    print(f"🔍 Checking stock in: {', '.join(locations.mapped('name'))}")

    # 2. Find all quants in these locations
    quants = env['stock.quant'].search([
        ('location_id', 'in', locations.ids),
        ('quantity', '>', 0)
    ])
    
    if not quants:
        print("✅ No stock found in these locations. Clean!")
        return

    print(f"📦 Found {len(quants)} existing stock records. Validating against Weighbridge records...")

    deleted_count = 0
    cleared_mt = 0.0

    for quant in quants:
        # Check if this lot ever passed through a Weighbridge (FGR) picking
        # We check pickings linked to this lot or product arrival
        valid_pickings = env['stock.picking'].search([
            ('x_is_production_release', '=', True),
            ('state', '=', 'done'),
            ('location_dest_id', '=', quant.location_id.id),
            ('move_ids.product_id', '=', quant.product_id.id)
        ])
        
        # We also check if the lot itself was created/linked to an FGR
        # (This is more robust if lots are correctly tracked)
        lot_in_fgr = False
        if quant.lot_id:
             moves_with_lot = env['stock.move.line'].search([
                 ('lot_id', '=', quant.lot_id.id),
                 ('picking_id.x_is_production_release', '=', True),
                 ('picking_id.state', '=', 'done')
             ])
             if moves_with_lot:
                 lot_in_fgr = True

        if not valid_pickings and not lot_in_fgr:
            # This stock record did NOT come from a weighbridge. 
            # It's either "ghost stock" from a direct MO completion or a manual adjustment.
            print(f"🧨 REMOVING UNVALIDATED STOCK: {quant.product_id.display_name} | Lot: {quant.lot_id.name if quant.lot_id else 'N/A'} | Qty: {quant.quantity} MT")
            
            cleared_mt += quant.quantity
            deleted_count += 1
            
            # Use 'action_apply_inventory' logic but manual set to 0 is faster for cleanup scripts
            # In a real Odoo environment, we should record a scrap or adjustment.
            # For this 'hard cleanup' request, we set quantity to 0.
            quant.write({'inventory_quantity': 0})
            quant.action_apply_inventory()

    print(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    print(f"✅ CLEANUP COMPLETE")
    print(f"🗑️ Removed {deleted_count} unvalidated stock entries.")
    print(f"📉 Total Volume Cleared: {cleared_mt:.2f} MT")
    print(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")

if __name__ == '__main__':
    # This part depends on how you run the script (e.g. via odoo-bin shell)
    # cleanup_unvalidated_stock(env)
    pass
