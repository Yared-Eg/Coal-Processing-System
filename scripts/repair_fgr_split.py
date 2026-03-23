
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

def repair_multi_product_fgrs():
    conf_path = r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'
    odoo.tools.config.parse_config(['-c', conf_path])
    
    registry = Registry('Coal_pro')
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # 1. Find FGR Pickings with more than 1 move
        fgrs = env['stock.picking'].search([
            ('x_is_production_release', '=', True),
            ('state', 'not in', ('done', 'cancel'))
        ])
        
        fgr_type = env.ref('coal_operations_community.picking_type_finished_goods_receipt', raise_if_not_found=False)

        for picking in fgrs:
            if len(picking.move_ids) <= 1:
                continue
            
            print(f"Repairing Multi-Product Picking: {picking.name} (Origin: {picking.origin})")
            
            # Identify the "Primary" lab from origin
            lab_name = False
            if 'LAB/' in picking.origin:
                import re
                match = re.search(r'LAB/\d+', picking.origin)
                if match:
                    lab_name = match.group(0)
            
            primary_lab = env['coal.lab.analysis'].search([('name', '=', lab_name)], limit=1) if lab_name else False
            primary_product = primary_lab.product_id if primary_lab else False
            
            if not primary_product:
                print(f"  Could not determine primary product for {picking.name}. Skipping.")
                continue
                
            print(f"  Primary Product based on Lab: {primary_product.name}")
            
            # Split the picking
            to_remove = picking.move_ids.filtered(lambda m: m.product_id != primary_product)
            for move in to_remove:
                print(f"  Removing Move: {move.product_id.name}")
                
                # Check if this removed product has its OWN lab analysis
                other_lab = env['coal.lab.analysis'].search([
                    ('sample_id.mo_id', '=', picking.production_id.id),
                    ('product_id', '=', move.product_id.id),
                    ('state', '=', 'approved')
                ], limit=1)
                
                if other_lab:
                    # Create a NEW picking for this other lab
                    print(f"  Creating new picking for {move.product_id.name} (Lab: {other_lab.name})")
                    new_origin = f"QC Approval: {other_lab.name} ({picking.production_id.name})"
                    
                    # Check if already exists first
                    existing_new = env['stock.picking'].search([
                        ('origin', '=', new_origin),
                        ('state', '!=', 'cancel')
                    ], limit=1)
                    
                    if not existing_new:
                        new_picking = env['stock.picking'].create({
                            'picking_type_id': picking.picking_type_id.id,
                            'location_id': picking.location_id.id,
                            'location_dest_id': picking.location_dest_id.id,
                            'origin': new_origin,
                            'x_is_production_release': True,
                            'production_id': picking.production_id.id,
                            'move_ids': [(0, 0, {
                                'description_picking': move.description_picking,
                                'product_id': move.product_id.id,
                                'product_uom_qty': move.product_uom_qty,
                                'product_uom': move.product_uom.id,
                                'location_id': move.location_id.id,
                                'location_dest_id': move.location_dest_id.id,
                                'production_id': picking.production_id.id,
                            })],
                        })
                        new_picking.action_confirm()
                        # Assign Lot if possible
                        if other_lab.lot_id:
                            for nm in new_picking.move_ids:
                                nm.move_line_ids.write({'lot_id': other_lab.lot_id.id, 'quantity': move.product_uom_qty})
                    else:
                        print(f"  Picking already exists for {other_lab.name}: {existing_new.name}")

                # Finally unlink the move from the old picking
                move.unlink()
                
        cr.commit()
        print("REPAIR COMPLETE.")

if __name__ == "__main__":
    repair_multi_product_fgrs()
