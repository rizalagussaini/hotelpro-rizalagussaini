from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class HotelRoomType(models.Model):
    _name = 'hotel.room.type'
    _description = 'Tipe Kamar'
    _order = 'name'

    name = fields.Char(string='Nama', required=True)
    code = fields.Char(string='Kode', required=True)
    base_capacity = fields.Integer(string='Kapasitas Dasar', required=True, default=2)
    max_capacity = fields.Integer(string='Kapasitas Maks', required=True, default=2)
    currency_id = fields.Many2one(
        'res.currency', string='Mata Uang', required=True,
        default=lambda self: self.env.company.currency_id,
    )
    base_rate = fields.Monetary(string='Tarif Dasar', currency_field='currency_id')
    extra_adult_rate = fields.Monetary(
        string='Extra Dewasa per Malam', currency_field='currency_id',
        help='Dikenakan per dewasa di atas kapasitas dasar, per malam.',
    )
    room_ids = fields.One2many('hotel.room', 'room_type_id', string='Kamar')
    rate_plan_ids = fields.One2many('hotel.rate.plan', 'room_type_id', string='Rate Plan')
    active = fields.Boolean(string='Aktif', default=True)

    _sql_constraints = [
        ('code_unique', 'unique(code)', 'Kode tipe kamar harus unik.'),
    ]

    @api.constrains('base_capacity', 'max_capacity')
    def _check_capacity(self):
        for rec in self:
            if rec.base_capacity < 1:
                raise ValidationError(_(
                    'Kapasitas dasar tipe kamar %(name)s minimal 1.', name=rec.name))
            if rec.max_capacity < rec.base_capacity:
                raise ValidationError(_(
                    'Kapasitas maks tipe kamar %(name)s tidak boleh lebih kecil '
                    'dari kapasitas dasar.', name=rec.name))

    @api.constrains('base_rate', 'extra_adult_rate')
    def _check_rates(self):
        for rec in self:
            if rec.base_rate < 0 or rec.extra_adult_rate < 0:
                raise ValidationError(_(
                    'Tarif tipe kamar %(name)s tidak boleh negatif.', name=rec.name))

    def _get_default_rate_plan(self):
        """Rate plan default milik tipe kamar ini (kosong bila belum ada)."""
        if not self:
            return self.env['hotel.rate.plan']
        self.ensure_one()
        return self.env['hotel.rate.plan'].search([
            ('room_type_id', '=', self.id),
            ('is_default', '=', True),
        ], limit=1)
