from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

# Urutan mengikuti date.weekday(): 0 = Senin ... 6 = Minggu
DAY_FIELDS = (
    'apply_mon', 'apply_tue', 'apply_wed', 'apply_thu',
    'apply_fri', 'apply_sat', 'apply_sun',
)


class HotelRateSeason(models.Model):
    _name = 'hotel.rate.season'
    _description = 'Musim Tarif'
    _order = 'priority desc, date_start'

    rate_plan_id = fields.Many2one(
        'hotel.rate.plan', string='Rate Plan', required=True, ondelete='cascade')
    name = fields.Char(string='Nama', required=True)
    date_start = fields.Date(string='Tanggal Mulai', required=True)
    date_end = fields.Date(string='Tanggal Akhir', required=True)
    apply_mon = fields.Boolean(string='Sen', default=True)
    apply_tue = fields.Boolean(string='Sel', default=True)
    apply_wed = fields.Boolean(string='Rab', default=True)
    apply_thu = fields.Boolean(string='Kam', default=True)
    apply_fri = fields.Boolean(string='Jum', default=True)
    apply_sat = fields.Boolean(string='Sab', default=True)
    apply_sun = fields.Boolean(string='Min', default=True)
    percent = fields.Float(string='Persen (%)', help='Contoh: 15 berarti tarif dasar +15%.')
    priority = fields.Integer(
        string='Prioritas', default=10, help='Angka lebih besar menang bila musim tumpang tindih.')

    @api.constrains('date_start', 'date_end')
    def _check_dates(self):
        for rec in self:
            if rec.date_end < rec.date_start:
                raise ValidationError(_(
                    'Tanggal akhir musim %(name)s tidak boleh sebelum tanggal mulai.',
                    name=rec.name))

    @api.constrains(*DAY_FIELDS)
    def _check_days(self):
        for rec in self:
            if not any(rec[f] for f in DAY_FIELDS):
                raise ValidationError(_(
                    'Musim %(name)s harus berlaku minimal di 1 hari.', name=rec.name))

    @api.constrains('percent')
    def _check_percent(self):
        for rec in self:
            if rec.percent <= -100:
                raise ValidationError(_(
                    'Persen musim %(name)s harus lebih besar dari -100.', name=rec.name))

    def _applies_to(self, date):
        self.ensure_one()
        return (self.date_start <= date <= self.date_end
                and bool(self[DAY_FIELDS[date.weekday()]]))
