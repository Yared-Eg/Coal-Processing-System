# -*- coding: utf-8 -*-
import logging
from odoo import api, fields, models, SUPERUSER_ID

_logger = logging.getLogger(__name__)

def reset_clean_coal_stock(env):
    """
    Hard reset of all Clean Coal and Reject on-hand quantities.
    Used to clear legacy data after workflow redesign.
    """
    # 1. Identify Target Locations
    location_names = [
        'Clean Coal – Grade A (Coarse)',
        'Clean Coal – Grade A (Fine)',
        'Clean Coal – Grade B (Coarse)',
        'Clean Coal – Grade B (Fine)',
        'WIP / Reject Storage'
    ]
    
    locations = env['stock.location'].search([
        ('name', 'in', location_names),
        ('usage', '=', 'internal')
    ])
    
    if not locations:
        print("❌ No Clean Coal or Reject locations found for reset.")
        # Fallback: search for locations with these strings in name
        locations = env['stock.location'].search([
            '|', '|',
            ('name', 'ilike', 'Clean Coal'),
            ('name', 'ilike', 'Grade'),
            ('name', 'ilike', 'Reject'),
            ('usage', '=', 'internal')
        ])
    
    if not locations:
        print("❌ Could not identify any target locations for reset.")
        return

    print(f"🔍 Resetting stock in: {', '.join(locations.mapped('name'))}")

    # 2. Find all quants with quantity > 0 in these locations
    quants = env['stock.quant'].search([
        ('location_id', 'in', locations.ids),
        ('quantity', '!=', 0)
    ])
    
    if not quants:
        print("✅ No stock found in these locations. Already empty!")
        return

    print(f"📦 Found {len(quants)} stock records to clear.")

    total_cleared = 0
    cleared_volume = 0.0

    for quant in quants:
        try:
            qty = quant.quantity
            print(f"🧨 Clearing: {quant.product_id.display_name} | Lot: {quant.lot_id.name if quant.lot_id else 'N/A'} | Qty: {qty} MT")
            
            # Use inventory adjustment method to zero it out correctly in Odoo
            quant.inventory_quantity = 0
            quant.action_apply_inventory()
            
            total_cleared += 1
            cleared_volume += qty
        except Exception as e:
            print(f"⚠️ Failed to clear {quant.id}: {str(e)}")

    print(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    print(f"✅ STOCK RESET COMPLETE")
    print(f"🗑️ Records Zerod: {total_cleared}")
    print(f"📉 Total Volume Removed: {cleared_volume:.2f} MT")
    print(f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")

if __name__ == '__main__':
    # Usage: python odoo-bin shell -d <DB_NAME> < path/to/this_script.py
    reset_clean_coal_stock(env)
