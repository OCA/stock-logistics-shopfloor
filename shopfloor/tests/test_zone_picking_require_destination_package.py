# Copyright 2020 Camptocamp SA (http://www.camptocamp.com)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
from .test_zone_picking_base import ZonePickingCommonCase

# pylint: disable=missing-return


class ZonePickingRequireDestinationPackageCase(ZonePickingCommonCase):
    """Tests zone picking with `require_destination_package` enabled.

    * /set_destination

    """

    def setUp(self):
        super().setUp()
        self.service.work.current_picking_type = self.picking1.picking_type_id
        self.service.work.menu.sudo().require_destination_package = True
        self.move_line = self.picking1.move_line_ids[0]
        self.zone_location = self.zone_location
        self.picking_type = self.picking1.picking_type_id

    def _set_destination(self, quantity, barcode=None):
        return self.service.dispatch(
            "set_destination",
            params={
                "move_line_id": self.move_line.id,
                "barcode": barcode or self.move_line.location_dest_id.barcode,
                "quantity": quantity,
                "confirmation": None,
            },
        )

    def test_set_destination_no_result_package(self):
        # when no packing is set, you can set the destination directly
        # without the need to pack the product
        self.move_line.result_package_id = False
        response = self._set_destination(self.move_line.quantity)
        self.assert_response_set_line_destination(
            response,
            self.zone_location,
            self.picking_type,
            self.move_line,
            qty_done=self.move_line.quantity,
            message=self.service.msg_store.dest_package_required(),
        )
        self.service.work.menu.sudo().require_destination_package = False
        response = self._set_destination(self.move_line.quantity)
        move_lines = self.service._find_location_move_lines()
        move_lines = move_lines.sorted(lambda x: x.move_id.priority, reverse=True)
        self.assert_response_select_line(
            response,
            self.zone_location,
            self.picking_type,
            move_lines,
            message=self.service.msg_store.confirm_pack_moved(),
        )

    def test_set_destination_partial_qty_from_package(self):
        # the line moves a whole package (result package == source package):
        # a partial quantity must still require a destination package,
        # otherwise the partial quantity is moved without any package
        self.assertEqual(self.move_line.package_id, self.move_line.result_package_id)
        response = self._set_destination(self.move_line.quantity - 1)
        self.assert_response_set_line_destination(
            response,
            self.zone_location,
            self.picking_type,
            self.move_line,
            qty_done=self.move_line.quantity - 1,
            message=self.service.msg_store.dest_package_required(),
        )

    def test_set_destination_full_qty_from_package(self):
        # moving a whole package to a location does not require a
        # destination package
        self.assertEqual(self.move_line.package_id, self.move_line.result_package_id)
        response = self._set_destination(self.move_line.quantity)
        move_lines = self.service._find_location_move_lines()
        move_lines = move_lines.sorted(lambda x: x.move_id.priority, reverse=True)
        self.assert_response_select_line(
            response,
            self.zone_location,
            self.picking_type,
            move_lines,
            message=self.service.msg_store.confirm_pack_moved(),
        )
