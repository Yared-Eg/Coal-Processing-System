
import sys
import logging
odoo_path = r'c:\Program Files\Odoo 19.0.20260201\server'
sys.path.append(odoo_path)

import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

config_file = r'c:\Program Files\Odoo 19.0.20260201\server\odoo.conf'
odoo.tools.config.parse_config(['-c', config_file])

db_name = 'Coal_pro'
registry = Registry(db_name)

_logger = logging.getLogger(__name__)

def delete_mo_data(env):
    # 1. Identify Target MOs
    target_mos = env['mrp.production'].search([('name', '!=', 'WH/MO/00088')])
    
    if not target_mos:
        print("No Manufacturing Orders found to delete (excluding WH/MO/00088).")
        return

    print(f"Found {len(target_mos)} Manufacturing Orders to delete.")
    
    # Collect related IDs for reporting/verification
    mo_ids = target_mos.ids
    mo_names = target_mos.mapped('name')
    print(f"Deleting MOs: {mo_names}")

    # 2. Identify Linked Data
    # Stock Moves (Raw & Finished)
    moves = env['stock.move'].search([
        '|', ('raw_material_production_id', 'in', mo_ids),
        ('production_id', 'in', mo_ids)
    ])
    move_ids = moves.ids
    
    # Stock Move Lines
    move_lines = env['stock.move.line'].search([('move_id', 'in', move_ids)])
    
    # Work Orders
    workorders = env['mrp.workorder'].search([('production_id', 'in', mo_ids)])
    
    # Generated Stock Lots (Finished Goods form these MOs)
    # Be careful not to delete lots used by other things, but usually they are specific to the MO
    # We find lots produced by these MOs
    produced_lots = env['stock.lot'].search([('x_production_id', 'in', mo_ids)])
    
    # Samples & Analysis
    samples = env['coal.sample'].search([('mo_id', 'in', mo_ids)])
    analyses = env['coal.lab.analysis'].search([('sample_id', 'in', samples.ids)])

    # 3. Execution - Deletion Order matters to avoid constraints
    
    print(f"Deleting {len(analyses)} linked Lab Analyses...")
    analyses.unlink()
    
    print(f"Deleting {len(samples)} linked Coal Samples...")
    samples.unlink()

    print(f"Deleting {len(workorders)} Work Orders...")
    # Use SQL for speed/safety against state constraints
    if workorders:
        env.cr.execute("DELETE FROM mrp_workorder WHERE id IN %s", (tuple(workorders.ids),))

    print(f"Deleting {len(move_lines)} Stock Move Lines...")
    if move_lines:
        env.cr.execute("DELETE FROM stock_move_line WHERE id IN %s", (tuple(move_lines.ids),))

    print(f"Deleting {len(moves)} Stock Moves...")
    if moves:
        # Also clear valuation layers linked to moves?
        # env.cr.execute("DELETE FROM stock_valuation_layer WHERE stock_move_id IN %s", (tuple(moves.ids),))
        env.cr.execute("DELETE FROM stock_move WHERE id IN %s", (tuple(moves.ids),))

    print(f"Deleting {len(produced_lots)} Produced Lots and their Quants...")
    if produced_lots:
        # Delete quants for these lots
        quants = env['stock.quant'].search([('lot_id', 'in', produced_lots.ids)])
        if quants:
            env.cr.execute("DELETE FROM stock_quant WHERE id IN %s", (tuple(quants.ids),))
        
        # Delete the lots
        env.cr.execute("DELETE FROM stock_lot WHERE id IN %s", (tuple(produced_lots.ids),))

    print(f"Deleting {len(target_mos)} Manufacturing Orders...")
    if mo_ids:
        env.cr.execute("DELETE FROM mrp_production WHERE id IN %s", (tuple(mo_ids),))

    # Commit the transaction
    env.cr.commit()
    print("Deletion complete. WH/MO/00088 should be the only survivor.")

with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    delete_mo_data(env)

