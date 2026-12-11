from odoo import fields, models


class HotelRoom(models.Model):
    _name = 'hotel.room'
    _description = 'Kamar'
    _order = 'name'

    name = fields.Char(string='Nomor', required=True)
    floor = fields.Integer(string='Lantai')
    room_type_id = fields.Many2one(
        'hotel.room.type', string='Tipe Kamar', required=True, ondelete='restrict')
    state = fields.Selection([
        ('available', 'Tersedia'),
        ('occupied', 'Terisi'),
        ('maintenance', 'Perbaikan'),
    ], string='Status Kamar', required=True, default='available')
    housekeeping_state = fields.Selection([
        ('clean', 'Bersih'),
        ('dirty', 'Kotor'),
    ], string='Housekeeping', required=True, default='clean')
    active = fields.Boolean(string='Aktif', default=True)

    _sql_constraints = [
        ('name_unique', 'unique(name)', 'Nomor kamar harus unik.'),
    ]
