from datetime import timedelta

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import float_round

# Context flag: hanya method action_* yang boleh mengubah state.
STATE_CHANGE_CONTEXT = 'hotel_allow_state_change'
# Field yang memengaruhi tarif; dikunci bila ada malam ditagih atau sudah check-out.
PRICING_FIELDS = ('room_type_id', 'rate_plan_id', 'check_in', 'check_out')
# Varian C: diskon menginap panjang.
LONG_STAY_MIN_NIGHTS = 7
LONG_STAY_DISCOUNT_PERCENT = 10


class HotelReservation(models.Model):
    _name = 'hotel.reservation'
    _description = 'Reservasi Hotel'
    _inherit = ['mail.thread']
    _order = 'check_in desc, id desc'

    name = fields.Char(string='Nomor', required=True, readonly=True, copy=False, default='/')
    partner_id = fields.Many2one(
        'res.partner', string='Tamu', required=True, tracking=True)
    room_type_id = fields.Many2one(
        'hotel.room.type', string='Tipe Kamar', required=True, ondelete='restrict',
        tracking=True)
    rate_plan_id = fields.Many2one(
        'hotel.rate.plan', string='Rate Plan', ondelete='restrict',
        compute='_compute_rate_plan_id', store=True, readonly=False, precompute=True,
        domain="[('room_type_id', '=', room_type_id)]", tracking=True)
    room_id = fields.Many2one(
        'hotel.room', string='Kamar', ondelete='restrict',
        domain="[('room_type_id', '=', room_type_id)]", tracking=True)
    check_in = fields.Date(string='Check-in', required=True, tracking=True)
    check_out = fields.Date(string='Check-out', required=True, tracking=True)
    adults = fields.Integer(string='Dewasa', required=True, default=1)
    children = fields.Integer(string='Anak', default=0)
    state = fields.Selection([
        ('pending', 'Pending'),
        ('confirmed', 'Confirmed'),
        ('checked_in', 'Check-in'),
        ('checked_out', 'Check-out'),
        ('cancelled', 'Dibatalkan'),
        ('no_show', 'No-show'),
    ], string='Status', required=True, readonly=True, default='pending', copy=False,
        tracking=True)
    night_ids = fields.One2many('hotel.reservation.night', 'reservation_id', string='Malam')
    night_count = fields.Integer(
        string='Jumlah Malam', compute='_compute_night_count', store=True)
    currency_id = fields.Many2one(related='room_type_id.currency_id', store=True)
    room_subtotal = fields.Monetary(
        string='Subtotal Kamar', compute='_compute_amounts', store=True)
    discount_amount = fields.Monetary(
        string='Diskon Menginap Panjang', compute='_compute_amounts', store=True)
    extra_amount = fields.Monetary(
        string='Extra Tamu', compute='_compute_amounts', store=True)
    total_amount = fields.Monetary(
        string='Total', compute='_compute_amounts', store=True)

    # ------------------------------------------------------------------
    # Compute
    # ------------------------------------------------------------------
    @api.depends('room_type_id')
    def _compute_rate_plan_id(self):
        for rec in self:
            if rec.rate_plan_id and rec.rate_plan_id.room_type_id == rec.room_type_id:
                continue
            rec.rate_plan_id = rec.room_type_id._get_default_rate_plan()

    @api.depends('check_in', 'check_out')
    def _compute_night_count(self):
        for rec in self:
            if rec.check_in and rec.check_out and rec.check_out > rec.check_in:
                rec.night_count = (rec.check_out - rec.check_in).days
            else:
                rec.night_count = 0

    @api.depends('night_ids.rate', 'night_ids.extra_amount', 'night_count')
    def _compute_amounts(self):
        for rec in self:
            subtotal = sum(rec.night_ids.mapped('rate'))
            extra = sum(rec.night_ids.mapped('extra_amount'))
            discount = 0.0
            if rec.night_count >= LONG_STAY_MIN_NIGHTS:
                # Diskon hanya dari tarif kamar, dibulatkan ke rupiah terdekat.
                discount = float_round(
                    subtotal * LONG_STAY_DISCOUNT_PERCENT / 100,
                    precision_digits=0, rounding_method='HALF-UP')
            rec.room_subtotal = subtotal
            rec.discount_amount = discount
            rec.extra_amount = extra
            rec.total_amount = subtotal - discount + extra

    # ------------------------------------------------------------------
    # Constraints
    # ------------------------------------------------------------------
    @api.constrains('check_in', 'check_out')
    def _check_dates(self):
        for rec in self:
            if rec.check_out <= rec.check_in:
                raise ValidationError(_(
                    'Tanggal check-out harus setelah check-in (minimal 1 malam).'))

    @api.constrains('adults', 'children', 'room_type_id')
    def _check_guests(self):
        for rec in self:
            if rec.adults < 1:
                raise ValidationError(_('Jumlah dewasa minimal 1.'))
            if rec.children < 0:
                raise ValidationError(_('Jumlah anak tidak boleh negatif.'))
            total = rec.adults + rec.children
            if total > rec.room_type_id.max_capacity:
                raise ValidationError(_(
                    'Jumlah tamu (%(total)s) melebihi kapasitas maks tipe kamar '
                    '%(type)s (maks %(max)s).',
                    total=total, type=rec.room_type_id.name,
                    max=rec.room_type_id.max_capacity))

    @api.constrains('room_type_id', 'rate_plan_id', 'room_id')
    def _check_room_type_match(self):
        for rec in self:
            if not rec.rate_plan_id:
                raise ValidationError(_(
                    'Rate plan wajib diisi. Tipe kamar %(type)s belum punya rate plan default.',
                    type=rec.room_type_id.name))
            if rec.rate_plan_id.room_type_id != rec.room_type_id:
                raise ValidationError(_(
                    'Rate plan %(plan)s bukan milik tipe kamar %(type)s.',
                    plan=rec.rate_plan_id.name, type=rec.room_type_id.name))
            if rec.room_id and rec.room_id.room_type_id != rec.room_type_id:
                raise ValidationError(_(
                    'Kamar %(room)s bertipe %(room_type)s, bukan %(type)s.',
                    room=rec.room_id.name, room_type=rec.room_id.room_type_id.name,
                    type=rec.room_type_id.name))

    # ------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if (vals.get('state', 'pending') != 'pending'
                    and not self.env.context.get(STATE_CHANGE_CONTEXT)):
                raise UserError(_(
                    'Reservasi baru selalu berstatus Pending. '
                    'Status hanya bisa diubah lewat tombol aksi.'))
            if vals.get('name', '/') == '/':
                vals['name'] = self.env['ir.sequence'].next_by_code('hotel.reservation') or '/'
        records = super().create(vals_list)
        records._sync_nights()
        return records

    def write(self, vals):
        if 'state' in vals and not self.env.context.get(STATE_CHANGE_CONTEXT):
            raise UserError(_(
                'Status reservasi tidak boleh diubah langsung. Gunakan tombol aksi '
                '(Konfirmasi, Check-in, Check-out, Batal, No-show).'))
        locked = [f for f in PRICING_FIELDS if f in vals]
        if locked:
            self._check_pricing_change_allowed(vals, locked)
        res = super().write(vals)
        if 'check_in' in vals or 'check_out' in vals:
            self._sync_nights()
        if locked:
            # Hitung ulang tarif sekarang, jangan menunggu flush.
            self.night_ids.flush_recordset(['rate', 'extra_amount', 'total_amount'])
        return res

    @api.ondelete(at_uninstall=False)
    def _unlink_except_billed_nights(self):
        for rec in self:
            if rec.night_ids.filtered('is_billed'):
                raise UserError(_(
                    'Reservasi %(name)s punya malam yang sudah ditagih dan tidak boleh dihapus.',
                    name=rec.name))

    def _is_field_changed(self, fname, value):
        self.ensure_one()
        field = self._fields[fname]
        if field.type == 'many2one':
            new_id = value.id if isinstance(value, models.BaseModel) else (value or False)
            return self[fname].id != new_id
        if field.type == 'date':
            return self[fname] != fields.Date.to_date(value)
        return self[fname] != value

    def _check_pricing_change_allowed(self, vals, fnames):
        for rec in self:
            changed = [f for f in fnames if rec._is_field_changed(f, vals[f])]
            if not changed:
                continue
            labels = ', '.join(rec._fields[f].string for f in changed)
            if rec.state == 'checked_out':
                raise UserError(_(
                    'Reservasi %(name)s sudah Check-out; %(fields)s tidak boleh diubah.',
                    name=rec.name, fields=labels))
            if rec.night_ids.filtered('is_billed'):
                raise UserError(_(
                    'Reservasi %(name)s punya malam yang sudah ditagih; '
                    '%(fields)s tidak boleh diubah.',
                    name=rec.name, fields=labels))

    def _sync_nights(self):
        """Satu baris per malam (check-in s/d sehari sebelum check-out).

        Baris yang tanggalnya masih berlaku dibiarkan (tarifnya tidak dihitung
        ulang); baris di luar rentang dihapus, kecuali sudah ditagih.
        """
        to_create = []
        for rec in self:
            wanted = set()
            if rec.check_in and rec.check_out:
                wanted = {rec.check_in + timedelta(days=i)
                          for i in range((rec.check_out - rec.check_in).days)}
            obsolete = rec.night_ids.filtered(lambda n: n.date not in wanted)
            billed = obsolete.filtered('is_billed')
            if billed:
                raise UserError(_(
                    'Malam %(dates)s pada reservasi %(name)s sudah ditagih dan tidak boleh dihapus.',
                    dates=', '.join(str(d) for d in billed.mapped('date')), name=rec.name))
            existing = set((rec.night_ids - obsolete).mapped('date'))
            obsolete.unlink()
            to_create += [{'reservation_id': rec.id, 'date': d}
                          for d in sorted(wanted - existing)]
        if to_create:
            self.env['hotel.reservation.night'].create(to_create)

    # ------------------------------------------------------------------
    # Aksi status
    # ------------------------------------------------------------------
    def _check_state(self, allowed_states, action_label):
        labels = dict(self._fields['state'].selection)
        for rec in self:
            if rec.state not in allowed_states:
                raise UserError(_(
                    'Tidak bisa %(action)s reservasi %(name)s karena statusnya %(state)s. '
                    'Aksi ini hanya untuk status: %(allowed)s.',
                    action=action_label, name=rec.name, state=labels[rec.state],
                    allowed=', '.join(labels[s] for s in allowed_states)))

    def _set_state(self, new_state):
        return self.with_context(**{STATE_CHANGE_CONTEXT: True}).write({'state': new_state})

    def action_confirm(self):
        self._check_state(['pending'], _('konfirmasi'))
        return self._set_state('confirmed')

    def action_check_in(self):
        self._check_state(['confirmed'], _('check-in'))
        for rec in self:
            if not rec.room_id:
                raise UserError(_(
                    'Reservasi %(name)s belum punya kamar fisik. '
                    'Tetapkan kamar sebelum check-in.', name=rec.name))
        self.room_id.write({'state': 'occupied'})
        return self._set_state('checked_in')

    def action_check_out(self):
        self._check_state(['checked_in'], _('check-out'))
        self.room_id.write({'state': 'available', 'housekeeping_state': 'dirty'})
        return self._set_state('checked_out')

    def action_cancel(self):
        self._check_state(['pending', 'confirmed'], _('membatalkan'))
        return self._set_state('cancelled')

    def action_no_show(self):
        self._check_state(['pending', 'confirmed'], _('menandai no-show'))
        return self._set_state('no_show')
