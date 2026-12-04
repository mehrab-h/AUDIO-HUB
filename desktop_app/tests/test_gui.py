"""Offscreen GUI tests: the real MainWindow is built and driven (clicks, drags, demo device)."""
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PySide6.QtCore import QPoint, QPointF, QSettings, Qt  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402

from audiohub_desktop.main import create_app  # noqa: E402

APP = create_app([])

from audiohub_desktop.window import MainWindow  # noqa: E402
from audiohub_desktop import i18n  # noqa: E402


def spin(sec=0.15):
    end = time.time() + sec
    while time.time() < end:
        APP.processEvents()


def wait_for(cond, timeout=4.0):
    end = time.time() + timeout
    while time.time() < end:
        APP.processEvents()
        if cond():
            return True
        time.sleep(0.01)
    return False


class GuiCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.ini = os.path.join(self.tmp, "s.ini")
        self.win = self.make_window()

    def make_window(self, size=(1320, 820)):
        w = MainWindow(QSettings(self.ini, QSettings.Format.IniFormat))
        w.resize(*size)
        w.show()
        spin(0.1)
        return w

    def tearDown(self):
        self.win.close()
        spin(0.05)

    def demo(self):
        self.win.toggle_demo()
        self.assertTrue(wait_for(lambda: self.win.ctx.connected and self.win.ctx.state.title))
        return self.win.link.sim


class TestPagesAndShell(GuiCase):
    def test_every_page_builds_and_renders_in_both_languages(self):
        self.demo()
        for lang in ("fa", "en"):
            self.win.ctx.set_setting("language", lang)
            spin(0.1)
            for key in self.win.pages:
                self.win.navigate(key, animate=False)
                spin(0.05)
                img = self.win.grab().toImage()
                self.assertFalse(img.isNull())
                self.assertEqual(self.win.title.text(), i18n.tr(f"nav.{key}"))
        self.assertEqual(APP.layoutDirection(), Qt.LayoutDirection.LeftToRight)
        self.win.ctx.set_setting("language", "fa")
        self.assertEqual(APP.layoutDirection(), Qt.LayoutDirection.RightToLeft)

    def test_sidebar_side_follows_language(self):
        sb = self.win.shell.sidebar
        self.assertGreater(sb.x(), self.win.width() / 2)          # fa -> right
        self.win.ctx.set_setting("language", "en")
        spin(0.1)
        self.assertLess(sb.x(), 40)                               # en -> left

    def test_sidebar_modes(self):
        sh = self.win.shell
        self.win.ctx.set_setting("sidebar_mode", "compact")
        spin(0.5)
        self.assertEqual(sh.sidebar.width(), 76)
        self.assertTrue(all(b.compact for b in self.win.nav.values()))
        self.win.ctx.set_setting("sidebar_mode", "expanded")
        spin(0.5)
        self.assertEqual(sh.sidebar.width(), 236)
        self.win.ctx.set_setting("sidebar_mode", "auto")
        spin(0.4)
        self.assertFalse(sh.sidebar.isVisible())
        self.assertGreater(sh.content.width(), self.win.width() - 40)   # content uses full width
        from PySide6.QtCore import QEvent
        APP.sendEvent(sh.hot, QEvent(QEvent.Type.Enter))
        spin(0.5)
        self.assertTrue(sh.sidebar.isVisible())
        self.assertGreaterEqual(sh.reveal, 0.99)
        APP.sendEvent(sh.sidebar, QEvent(QEvent.Type.Leave))
        spin(1.0)
        self.assertFalse(sh.sidebar.isVisible())

    def test_player_layouts_fit_inside_page_at_minimum_size(self):
        self.win.close()
        self.win = self.make_window((1180, 700))
        self.assertEqual((self.win.width(), self.win.height()), (1180, 700))
        self.demo()
        self.win.navigate("player", animate=False)
        page = self.win.pages["player"]
        for lang in ("fa", "en"):
            self.win.ctx.set_setting("language", lang)
            for layout in ("center", "split", "floating"):
                self.win.ctx.set_setting("player_layout", layout)
                spin(0.1)
                bounds = page.rect().adjusted(-1, -1, 1, 1)
                for name in ("info", "ctrl", "panel"):
                    r = getattr(page, name).geometry()
                    self.assertTrue(bounds.contains(r), f"{lang}/{layout}/{name} {r} outside {page.rect()}")
                # controls never overlap the info block
                self.assertFalse(page.info.geometry().intersects(page.ctrl.geometry()), f"{lang}/{layout} overlap")
                cover = page.cover.geometry()
                self.assertFalse(cover.adjusted(14, 14, -14, -14).intersects(page.ctrl.geometry()),
                                 f"{lang}/{layout} cover covers controls")

    def test_settings_persist_across_restart(self):
        self.win.ctx.set_setting("player_layout", "split")
        self.win.ctx.set_setting("blur", 12)
        self.win.ctx.set_setting("language", "en")
        self.win.close()
        w2 = self.make_window()
        self.assertEqual((w2.ctx.settings.player_layout, w2.ctx.settings.blur, w2.ctx.settings.language),
                         ("split", 12, "en"))
        w2.close()
        self.win = self.make_window()

    def test_desktop_settings_never_send_commands(self):
        sim = self.demo()
        n = len(sim.log)
        for k, v in (("blur", 5), ("backdrop_mode", "album"), ("sidebar_mode", "compact"), ("language", "en"),
                     ("player_layout", "floating"), ("glass_transparency", 10), ("performance_mode", True)):
            self.win.ctx.set_setting(k, v)
        spin(0.3)
        new = [x for x in sim.log[n:] if "|get" not in x]
        self.assertEqual(new, [])

    def test_backdrop_modes_and_perf_mode_render(self):
        for mode in ("album", "signature", "hybrid"):
            self.win.ctx.set_setting("backdrop_mode", mode)
            spin(0.05)
            self.assertFalse(self.win.grab().toImage().isNull())
        self.win.ctx.set_setting("performance_mode", True)
        self.assertFalse(self.win.shell.ambient.timer.isActive())

    def test_manual_cover_drives_palette(self):
        from PySide6.QtGui import QColor, QImage
        img = QImage(64, 64, QImage.Format.Format_RGB32)
        img.fill(QColor("#e02020"))
        self.win.ctx.set_manual_cover(img)
        c = self.win.ctx.palette[0]
        self.assertLess(abs(c.hue() - 0), 12)
        self.assertFalse(self.win.ctx.cover_is_placeholder)
        self.win.ctx.set_manual_cover(None)
        self.assertTrue(self.win.ctx.cover_is_placeholder)


class TestDemoDevice(GuiCase):
    def test_controls_reach_device_and_state_comes_back(self):
        sim = self.demo()
        p = self.win.pages["player"]
        self.assertEqual(p.info.title.text(), "Midnight City")
        self.assertEqual(p.ctrl.slider.value(), 92)
        p.ctrl.play.click()
        self.assertTrue(wait_for(lambda: sim.play == 2))
        self.assertTrue(wait_for(lambda: p.ctrl.play.kind == "play"))
        p.ctrl.play.click()
        self.assertTrue(wait_for(lambda: sim.play == 1))
        p.ctrl.next.click()
        self.assertTrue(wait_for(lambda: p.info.title.text() == "Instant Crush"))
        p.ctrl.slider.setValue(33)
        self.assertTrue(wait_for(lambda: sim.volume == 33))
        pos = sim.position_ms
        p.ctrl.ff.click()
        self.assertTrue(wait_for(lambda: sim.position_ms >= pos + 9000))

    def test_volume_not_overwritten_while_user_drags(self):
        sim = self.demo()
        p = self.win.pages["player"]
        p.ctrl.slider.setValue(10)
        sim.volume = 92
        spin(1.0)   # polling returns 92 within the 1.2 s guard window
        self.assertEqual(p.ctrl.slider.value(), 10)

    def test_device_settings_and_rgb(self):
        sim = self.demo()
        d = self.win.pages["device"]
        d.theme.buttons["light"].click()
        self.assertTrue(wait_for(lambda: sim.dark is False))
        d.fa_font.setCurrentIndex(2)
        d.fa_font.activated.emit(2)
        self.assertTrue(wait_for(lambda: sim.persian_font == 2))
        d.backlight.slider.setValue(77)
        self.assertTrue(wait_for(lambda: sim.backlight == 77))
        r = self.win.pages["rgb"]
        r.enabled.setChecked(True)
        r.effect.setCurrentIndex(2)
        r.effect.activated.emit(2)
        r.hue.slider.setValue(280)
        self.assertTrue(wait_for(lambda: sim.rgb.enabled and sim.rgb.effect == 2 and sim.rgb.hue == 280))
        self.assertFalse(any("nack" in x for x in sim.log))

    def test_controls_disabled_and_toast_when_offline(self):
        p = self.win.pages["player"]
        self.assertFalse(p.ctrl.play.isEnabled())
        self.assertFalse(self.win.pages["device"].backlight.slider.isEnabled())
        self.assertFalse(self.win.ctx.send(b"AHPC/1|GET\n"))
        self.assertTrue(self.win.toast.isVisible())

    def test_demo_exit_resets_ui(self):
        self.demo()
        self.win.toggle_demo()
        spin(0.2)
        self.assertFalse(self.win.ctx.connected)
        self.assertEqual(self.win.pages["player"].info.title.text(), "Audio Hub")
        self.assertTrue(self.win.connect_btn.isEnabled() or not self.win._selected_port())

    def test_diagnostics_logs_traffic(self):
        self.demo()
        d = self.win.pages["diagnostics"]
        self.assertTrue(any("RX" in t and "STATE" in t for _k, t in d.lines))
        self.assertGreater(d.table.rowCount(), 10)
        d.pause.setChecked(True)
        n = len(d.lines)
        spin(1.2)
        self.assertEqual(len(d.lines), n)


class TestDesigner(GuiCase):
    def setUp(self):
        super().setUp()
        self.win.navigate("designer", animate=False)
        self.pg = self.win.pages["designer"]
        spin(0.1)

    def scene_to_view(self, x, y):
        return self.pg.canvas.mapFromScene(QPointF(x, y))

    def test_drag_moves_element_snaps_and_undo(self):
        c, doc = self.pg.canvas, self.pg.doc
        i = next(k for k, e in enumerate(doc.elements) if e.kind == "clock")
        e0 = doc.elements[i]
        start = self.scene_to_view(e0.x + 10, e0.y + 8)
        end = self.scene_to_view(e0.x + 10 + 40, e0.y + 8 + 24)
        vp = c.viewport()
        QTest.mousePress(vp, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, start)
        QTest.mouseMove(vp, QPoint((start.x() + end.x()) // 2, (start.y() + end.y()) // 2))
        QTest.mouseMove(vp, end)
        QTest.mouseRelease(vp, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, end)
        e1 = doc.elements[i]
        self.assertEqual(c.selected, i)
        self.assertGreater(e1.x, e0.x + 25)
        self.assertEqual(e1.x % 8, 0)
        self.assertEqual(e1.y % 8, 0)
        self.assertEqual((e1.width, e1.height), (e0.width, e0.height))
        self.assertEqual(self.pg.f_x.value(), int(e1.x))
        self.pg.undo()
        self.assertEqual((doc.elements[i].x, doc.elements[i].y), (e0.x, e0.y))
        self.pg.redo()
        self.assertEqual(doc.elements[i].x, e1.x)

    def test_resize_handle(self):
        c, doc = self.pg.canvas, self.pg.doc
        i = next(k for k, e in enumerate(doc.elements) if e.kind == "progress")
        c.select(i)
        e0 = doc.elements[i]
        handle = self.scene_to_view(e0.x + e0.width, e0.y + e0.height / 2)      # right-middle
        target = self.scene_to_view(e0.x + e0.width - 40, e0.y + e0.height / 2)
        vp = c.viewport()
        QTest.mousePress(vp, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, handle)
        QTest.mouseMove(vp, target)
        QTest.mouseRelease(vp, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, target)
        e1 = doc.elements[i]
        self.assertLess(e1.width, e0.width - 30)
        self.assertEqual(e1.x, e0.x)
        self.assertEqual(e1.height, e0.height)

    def test_inspector_fields_and_other_controls_wired(self):
        pg, doc = self.pg, self.pg.doc
        i = next(k for k, e in enumerate(doc.elements) if e.kind == "title")
        pg.canvas.select(i)
        pg.f_radius.setValue(13)
        pg.f_rot.setValue(15)
        pg.f_opacity.setValue(60)
        pg.f_font.setValue(20)
        pg.f_align.buttons["right"].click()
        pg.f_x.setValue(12)
        pg.f_w.setValue(100)
        pg.set_color("text_color", "#ff0000")
        pg.set_color("color", "#112233")
        pg.f_name.setText("Renamed")
        pg.f_name.editingFinished.emit()
        pg.f_text.setText("Hello")
        pg.f_text.editingFinished.emit()
        e = doc.elements[i]
        self.assertEqual((e.border_radius, e.rotation, e.opacity, e.font_size, e.align, e.x, e.width),
                         (13, 15, 60, 20, "right", 12, 100))
        self.assertEqual((e.text_color, e.color, e.title, e.text), ("#ff0000", "#112233", "Renamed", "Hello"))
        pg.f_visible.setChecked(False)
        self.assertFalse(doc.elements[i].visible)
        self.assertIn("◌", pg.layers.item(len(doc.elements) - 1 - i).text())
        pg.f_visible.setChecked(True)
        pg.f_nofill.setChecked(True)
        self.assertEqual(doc.elements[i].color, "#00000000")

    def test_layers_add_duplicate_delete_order_and_keyboard(self):
        pg, doc, c = self.pg, self.pg.doc, self.pg.canvas
        n = len(doc.elements)
        idx = pg.add_element("shape")
        self.assertEqual(len(doc.elements), n + 1)
        self.assertEqual(pg.layers.count(), n + 1)
        pg.duplicate()
        self.assertEqual(len(doc.elements), n + 2)
        before = doc.elements[c.selected].x
        c.setFocus()
        QTest.keyClick(c, Qt.Key.Key_Right)
        self.assertEqual(doc.elements[c.selected].x, before + 1)
        QTest.keyClick(c, Qt.Key.Key_Right, Qt.KeyboardModifier.ShiftModifier)
        self.assertEqual(doc.elements[c.selected].x, before + 9)
        top = c.selected
        pg.move_layer(-1)
        self.assertEqual(c.selected, top - 1)
        QTest.keyClick(c, Qt.Key.Key_Delete)
        self.assertEqual(len(doc.elements), n + 1)
        pg.layers.setCurrentRow(0)                      # select front-most via the list
        self.assertEqual(c.selected, len(doc.elements) - 1)
        while pg.doc.can_undo:
            pg.undo()
        self.assertEqual(len(pg.doc.elements), n)

    def test_hidden_element_selectable_only_from_list(self):
        pg, doc = self.pg, self.pg.doc
        pg.canvas.select(0)
        pg.f_visible.setChecked(False)
        pg.canvas.select(-1)
        pg.layers.setCurrentRow(len(doc.elements) - 1)
        self.assertEqual(pg.canvas.selected, 0)

    def test_profiles_save_switch_delete_persist(self):
        pg = self.pg
        pg.add_element("clock")
        n = len(pg.doc.elements)
        self.assertTrue(pg.save_profile_as("Night"))
        pg.doc.remove(0)
        pg._after_structure_change()
        pg.switch_profile("Default")
        self.assertEqual(len(pg.doc.elements), n)         # Default kept its own copy
        pg.switch_profile("Night")
        self.assertEqual(len(pg.doc.elements), n - 1)
        self.assertTrue(pg.rename_profile("Late"))
        self.assertFalse(pg.rename_profile("Default"))
        pg.flush()
        self.win.close()
        w2 = self.make_window()
        pg2 = w2.pages["designer"]
        self.assertEqual(pg2.active, "Late")
        self.assertEqual(len(pg2.doc.elements), n - 1)
        self.assertTrue(pg2.delete_profile())
        self.assertEqual(pg2.active, "Default")
        self.assertFalse(pg2.delete_profile())
        w2.close()
        self.win = self.make_window()

    def test_live_mode_button_is_disabled_and_nothing_is_sent(self):
        sim = self.demo()
        n = len(sim.log)
        self.assertFalse(self.pg.live_device.isEnabled())
        self.pg.add_element("volume")
        spin(0.3)
        self.assertEqual([x for x in sim.log[n:] if "|get" not in x], [])

    def test_canvas_renders_every_kind(self):
        for kind in ("cover", "title", "artist", "progress", "clock", "volume", "visualizer", "status", "rgb", "shape", "custom"):
            self.pg.add_element(kind)
        spin(0.1)
        self.assertFalse(self.pg.canvas.grab().toImage().isNull())


class TestWidgetStudio(GuiCase):
    def test_board_creator_and_device_hand_off(self):
        self.demo()
        self.win.navigate("widgets", animate=False)
        ws = self.win.pages["widgets"]
        ws.add_to_board("clock")
        ws.add_to_board("track")
        self.assertEqual(len(ws.cards), 2)
        self.assertEqual(ws.cards[1].main.text(), "Midnight City")
        for t in ("text", "shape", "track"):
            ws.add_component(t)
        ws.comp_list.setCurrentRow(2)
        ws.move_component(-1)
        self.assertEqual([c["type"] for c in ws.draft.components], ["text", "track", "shape"])
        ws.remove_component()
        self.assertEqual(len(ws.draft.components), 2)
        ws.name_edit.setText("Mini")
        ws.target_combo.setCurrentIndex(2)       # universal
        self.assertTrue(ws.save_draft())
        ws.saved_list.setCurrentRow(0)
        ws._saved_to_board()
        self.assertEqual(len(ws.cards), 3)
        n = len(self.win.pages["designer"].doc.elements)
        ws._saved_to_device()
        self.assertEqual(len(self.win.pages["designer"].doc.elements), n + 1)
        ws.remove_from_board(0)
        self.assertEqual(len(ws.cards), 2)
        self.win.close()
        w2 = self.make_window()
        ws2 = w2.pages["widgets"]
        self.assertEqual(len(ws2.board_items), 2)
        self.assertEqual(ws2.customs[0].name, "Mini")
        w2.close()
        self.win = self.make_window()

    def test_empty_draft_is_refused(self):
        ws = self.win.pages["widgets"]
        self.assertFalse(ws.save_draft())


if __name__ == "__main__":
    unittest.main()


class TestNoClipping(GuiCase):
    def test_no_button_text_is_clipped_on_any_page_at_minimum_size(self):
        from PySide6.QtWidgets import QPushButton, QLabel
        self.win.close()
        self.win = self.make_window((1180, 700))
        self.demo()
        for lang in ("fa", "en"):
            self.win.ctx.set_setting("language", lang)
            for key in self.win.pages:
                self.win.navigate(key, animate=False)
                spin(0.1)
                for b in self.win.pages[key].findChildren(QPushButton):
                    if not b.isVisible() or not b.text() or b.property("variant") == "ghost":
                        continue
                    need = b.sizeHint().width() - 2          # squeezed below its own size hint == clipped
                    self.assertGreaterEqual(b.width(), need, f"{lang}/{key}: '{b.text()}' clipped ({b.width()} < {need})")
                for b in self.win.findChildren(QPushButton, options=Qt.FindChildOption.FindChildrenRecursively):
                    if b.isVisible() and b.text() and b.parent() is not None and b.window() is self.win:
                        need = b.sizeHint().width() - 2
                        self.assertGreaterEqual(b.width(), need, f"{lang}/{key}/header: '{b.text()}' clipped")
        title = self.win.title
        self.assertGreaterEqual(title.width(), title.fontMetrics().horizontalAdvance(title.text()))


class TestRefractionPanels(GuiCase):
    def test_sidebar_gets_refracted_rim_and_it_follows_settings(self):
        sb = self.win.shell.sidebar
        self.assertTrue(wait_for(lambda: sb._current_band() is not None, 5.0), "refraction band never built")
        _key, glass_img, rim_img, _ver = sb._current_band()
        self.assertFalse(glass_img.isNull())
        self.assertGreater(glass_img.pixelColor(2, glass_img.height() // 2).alpha(), 150)
        self.assertEqual(glass_img.pixelColor(glass_img.width() // 2, glass_img.height() // 2).alpha(), 0)
        # strength 0 and the toggle both switch it off, performance mode too
        self.win.ctx.set_setting("refraction", False)
        spin(0.2)
        self.assertIsNone(sb._current_band())
        self.win.ctx.set_setting("refraction", True)
        self.assertTrue(wait_for(lambda: sb._current_band() is not None, 5.0))
        self.win.ctx.set_setting("performance_mode", True)
        spin(0.2)
        self.assertIsNone(sb._current_band())
        self.win.ctx.set_setting("performance_mode", False)
        self.assertTrue(wait_for(lambda: sb._current_band() is not None, 5.0))

    def test_band_is_rebuilt_after_resize_and_album_change(self):
        sb = self.win.shell.sidebar
        self.assertTrue(wait_for(lambda: sb._current_band() is not None, 5.0))
        v0 = sb._band[3]
        self.win.ctx.set_setting("backdrop_mode", "signature")
        self.assertTrue(wait_for(lambda: sb._band is not None and sb._band[3] != v0, 5.0))
        self.win.resize(1500, 900)
        self.assertTrue(wait_for(lambda: sb._current_band() is not None
                                 and sb._band[1].height() == round(sb.height() * sb.devicePixelRatioF()), 5.0))

    def test_every_page_still_renders_with_refraction(self):
        self.demo()
        for key in self.win.pages:
            self.win.navigate(key, animate=False)
            spin(0.25)
            self.assertFalse(self.win.grab().toImage().isNull())
