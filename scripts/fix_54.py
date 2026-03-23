
import sys
odoo_path = r'c:\Program Files\Odoo 19.0.20260201\server'
sys.path.append(odoo_path)

import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

config_file = r'c:\Program Files\Odoo 19.0.20260201\server\odoo.conf'
odoo.tools.config.parse_config(['-c', config_file])

db_name = 'Coal_pro'
registry = Registry(db_name)

def fix_analysis_54(env):
    analysis = env['coal.lab.analysis'].search([('name', '=', 'LAB/00054')], limit=1)
    if not analysis:
        print("Analysis not found")
        return
        
    # 1. Get Picking Type
    picking_type = env.ref('coal_operations_community.picking_type_finished_goods_receipt')
    
    # 2. Get Source/Dest
    # Production (12) -> Clean Coal Grade B Fine (196)
    src_loc = env['stock.location'].browse(12)
    dest_loc = env['stock.location'].browse(196)
    
    # 3. Create Picking
    vals = {
        'picking_type_id': picking_type.id,
        'location_id': src_loc.id,
        'location_dest_id': dest_loc.id,
        'origin': f"QC Approval: {analysis.name}",
        'x_is_production_release': True,
    }
    picking = env['stock.picking'].create([vals])
    print(f"Created Picking: {picking.name}")
    
    # 4. Create Move
    move = env['stock.move'].create([{
        'name': f"FGR: {analysis.lot_id.name}",
        'product_id': analysis.product_id.id,
        'product_uom_qty': 1.0,
        'product_uom': analysis.product_id.uom_id.id,
        'picking_id': picking.id,
        'location_id': src_loc.id,
        'location_dest_id': dest_loc.id,
    }])
    
    # Link to MO move if exists
    mo = analysis.sample_id.mo_id or analysis.lot_id.x_production_id
    if mo:
        mo_move = mo.move_finished_ids.filtered(lambda m: m.product_id == analysis.product_id and m.state not in ['done', 'cancel'])
        if mo_move:
            print(f"Linking to MO Move: {mo_move.id}")
            mo_move.write({'picking_id': picking.id})
            
    # 5. Create Line
    env['stock.move.line'].create([{
        'picking_id': picking.id,
        'move_id': move.id,
        'product_id': move.product_id.id,
        'lot_id': analysis.lot_id.id,
        'quantity': 0,
        'location_id': src_loc.id,
        'location_dest_id': dest_loc.id,
        'product_uom_id': move.product_uom.id
    }])
    
    # 6. Link to Sample
    analysis.sample_id.write({'picking_id': picking.id})
    env.cr.commit()
    print("FINISHED SUCCESSFULLY")

with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    fix_analysis_54(env)
