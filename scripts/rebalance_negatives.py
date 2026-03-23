import sys
ODOO_PATH = r"C:\Program Files\Odoo 19.0.20260201\server"
sys.path.append(ODOO_PATH)
import odoo
from odoo import api, SUPERUSER_ID

def rebalance_lots_v2():
    db_name = "Coal_pro"
    config_file = r"C:\Program Files\Odoo 19.0.20260201\server\odoo.conf"
    odoo.tools.config.parse_config(['-c', config_file])
    registry = odoo.modules.registry.Registry.new(db_name)
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # 1. Find all negative internal quants
        neg_quants = env['stock.quant'].search([
            ('location_id.usage', '=', 'internal'),
            ('quantity', '<', 0)
        ])
        
        if not neg_quants:
            print("No negative quants found.")
            return

        print(f"Analyzing {len(neg_quants)} negative balances...")
        
        for nq in neg_quants:
            lot = nq.lot_id
            product = nq.product_id
            neg_loc = nq.location_id
            abs_neg_qty = abs(nq.quantity)
            
            # Find a positive quant of the same lot to "repay" the negative
            pq = env['stock.quant'].search([
                ('product_id', '=', product.id),
                ('lot_id', '=', lot.id if lot else False),
                ('location_id.usage', '=', 'internal'),
                ('location_id', '!=', neg_loc.id),
                ('quantity', '>', 0)
            ], limit=1)
            
            if pq:
                move_qty = min(abs_neg_qty, pq.quantity)
                print(f"  Rebalancing {move_qty} for {product.display_name} (Lot {lot.name if lot else 'None'}) from {pq.location_id.name} to {neg_loc.name}")
                
                picking_type = env['stock.picking.type'].search([
                    ('code', '=', 'internal'),
                    ('company_id', '=', env.company.id)
                ], limit=1)
                
                picking = env['stock.picking'].create({
                    'picking_type_id': picking_type.id,
                    'location_id': pq.location_id.id,
                    'location_dest_id': neg_loc.id,
                    'origin': "Auto-Rebalance Negative",
                })
                
                # Create move separately to avoid 'name' field issues in nested dict
                move = env['stock.move'].create({
                    'picking_id': picking.id,
                    'product_id': product.id,
                    'product_uom_qty': move_qty,
                    'product_uom': product.uom_id.id,
                    'location_id': pq.location_id.id,
                    'location_dest_id': neg_loc.id,
                    'description_picking': f"Rebalance {product.name}",
                })
                
                picking.action_confirm()
                
                # Process Move Line
                move.quantity = move_qty
                move.picked = True
                env['stock.move.line'].create({
                    'picking_id': picking.id,
                    'move_id': move.id,
                    'product_id': product.id,
                    'lot_id': lot.id if lot else False,
                    'quantity': move_qty,
                    'location_id': pq.location_id.id,
                    'location_dest_id': neg_loc.id,
                })
                
                picking.button_validate()
                print(f"  Success: {picking.name}")
            else:
                print(f"  Skipping {product.name}: No positive source found.")

if __name__ == "__main__":
    rebalance_lots_v2()
