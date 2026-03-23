
import os
import sys

# Add Odoo paths
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

def migrate_to_pickings():
    # Load config
    conf_path = r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'
    odoo.tools.config.parse_config(['-c', conf_path])
    
    registry = Registry('Coal_pro')
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # 1. Find FGR Picking Type
        fgr_type = env.ref('coal_operations_community.picking_type_finished_goods_receipt', raise_if_not_found=False)
        if not fgr_type:
            fgr_type = env['stock.picking.type'].search([('sequence_code', '=', 'FGR')], limit=1)
            
        if not fgr_type:
            print("FAILURE: FGR Picking Type not found.")
            return

        # 2. Iterate through ALL Approved Production Lab Analyses
        # These are the drivers for FGR Pickings
        labs = env['coal.lab.analysis'].search([
            ('analysis_category', '=', 'production'),
            ('state', '=', 'approved')
        ])
        print(f"Migrating based on {len(labs)} Approved Lab Analyses...")
        
        for lab in labs:
            mo = lab.sample_id.mo_id if lab.sample_id else False
            if not mo:
                continue
            
            origin_msg = f"QC Approval: {lab.name} ({mo.name})"
            
            # Check if picking already exists for this lab link
            existing = env['stock.picking'].search([
                ('origin', '=', origin_msg),
                ('x_is_production_release', '=', True)
            ], limit=1)
            
            if existing:
                if not existing.production_id:
                    existing.write({'production_id': mo.id})
                print(f"Skipping Lab {lab.name}: Picking {existing.name} already exists.")
                continue
                
            # Find representative weights from old records if available
            old_fgr = env['coal.finished.receipt'].search([('production_id', '=', mo.id)], limit=1)
            old_line = False
            if old_fgr:
                old_line = old_fgr.line_ids.filtered(lambda l: l.product_id == lab.product_id)
            
            net_qty = old_line[0].net_weight if old_line else 0.0
            # Source/Dest according to product grade
            src_loc = mo._get_coal_output_location(lab.product_id) if mo else fgr_type.default_location_src_id
            dest_loc = mo._get_coal_final_stock_location(lab.product_id) if mo else fgr_type.default_location_dest_id
            
            picking_vals = {
                'picking_type_id': fgr_type.id,
                'location_id': src_loc.id if src_loc else fgr_type.default_location_src_id.id,
                'location_dest_id': dest_loc.id if dest_loc else fgr_type.default_location_dest_id.id,
                'origin': origin_msg,
                'x_is_production_release': True,
                'production_id': mo.id,
                'first_weight': gross,
                'second_weight': tare,
                'move_ids': [(0, 0, {
                    'description_picking': lab.product_id.display_name,
                    'product_id': lab.product_id.id,
                    'product_uom_qty': net_qty,
                    'product_uom': lab.product_id.uom_id.id,
                    'location_id': src_loc.id if src_loc else fgr_type.default_location_src_id.id,
                    'location_dest_id': dest_loc.id if dest_loc else fgr_type.default_location_dest_id.id,
                    'production_id': mo.id,
                })],
            }
            
            picking = env['stock.picking'].create(picking_vals)
            picking.action_confirm()
            
            # Assign Lot
            if lab.lot_id:
                for move in picking.move_ids:
                    for line in move.move_line_ids:
                        line.write({'lot_id': lab.lot_id.id, 'quantity': net_qty})
            
            print(f"Created Picking {picking.name} for Lab {lab.name} ({lab.product_id.name})")

        # 3. Handle Legacy Rejects (No Labs)
        old_fgrs = env['coal.finished.receipt'].search([])
        for old in old_fgrs:
            reject_lines = old.line_ids.filtered(lambda l: 'REJECT' in (l.product_id.default_code or '').upper())
            for r_line in reject_lines:
                existing_r = env['stock.picking'].search([
                    ('production_id', '=', old.production_id.id),
                    ('origin', 'like', 'Legacy Reject'),
                    ('x_is_production_release', '=', True)
                ], limit=1)
                if existing_r:
                    continue

                origin_msg = f"Legacy Reject: {old.name} ({old.production_id.name})"
                picking_vals = {
                    'picking_type_id': fgr_type.id,
                    'location_id': fgr_type.default_location_src_id.id,
                    'location_dest_id': fgr_type.default_location_dest_id.id,
                    'origin': origin_msg,
                    'x_is_production_release': True,
                    'production_id': old.production_id.id,
                    'first_weight': r_line.gross_weight,
                    'second_weight': r_line.tare_weight,
                    'move_ids': [(0, 0, {
                        'description_picking': r_line.product_id.display_name,
                        'product_id': r_line.product_id.id,
                        'product_uom_qty': r_line.net_weight,
                        'product_uom': r_line.product_id.uom_id.id,
                        'location_id': fgr_type.default_location_src_id.id,
                        'location_dest_id': fgr_type.default_location_dest_id.id,
                        'production_id': old.production_id.id,
                    })],
                }
                picking = env['stock.picking'].create(picking_vals)
                picking.action_confirm()
                print(f"Created Picking {picking.name} for Reject of {old.production_id.name}")

        cr.commit()
        print("MIGRATION COMPLETE.")

if __name__ == "__main__":
    migrate_to_pickings()
