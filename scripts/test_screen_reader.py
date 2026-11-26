import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from PIL import Image
from screen_reader import normalize, parse_layout, ocr_image, find_label, stat_row, changed_screen


class ScreenReaderTests(unittest.TestCase):
    def test_normalization_preserves_name_identity(self):
        self.assertEqual(normalize('  PAUSE  '), 'pause')
        self.assertNotEqual(normalize('Player A'), normalize('Player B'))

    def test_layout_ignores_offscreen_nodes_and_entity_declarations(self):
        xml = '<hierarchy><node text="Pause" bounds="[300,0][400,40]" clickable="true" enabled="true"/><node text="Bad" bounds="[500,0][600,40]"/></hierarchy>'
        nodes = parse_layout(xml, 400, 240)
        self.assertEqual(len(nodes), 1)
        self.assertTrue(nodes[0]['enabled'])
        with self.assertRaises(ValueError):
            parse_layout('<!DOCTYPE test><hierarchy/>', 400, 240)

    def test_exact_unique_high_confidence_label_only(self):
        observation = {'frame_hash': 'hash', 'spans': [
            {'text': 'Pause', 'confidence': 0.99, 'bbox': [300, 0, 400, 40]}]}
        result = find_label(observation, 'pause')
        self.assertEqual(result['center'], [350, 20])
        self.assertFalse(result['dispatch'])
        observation['spans'].append(dict(observation['spans'][0]))
        self.assertEqual(find_label(observation, 'Pause')['status'], 'ambiguous')
        self.assertEqual(find_label(observation, 'Play')['status'], 'not_found')

    def test_stat_row_rejects_malformed_percentage_instead_of_guessing(self):
        observation = {'spans': [
            {'text': 'POSSESSION', 'confidence': 0.99, 'bbox': [100, 10, 200, 40]},
            {'text': '41%', 'confidence': 0.99, 'bbox': [10, 10, 50, 40]},
            {'text': '%69', 'confidence': 0.99, 'bbox': [250, 10, 300, 40]}]}
        result = stat_row(observation, 'POSSESSION')
        self.assertEqual(result['left']['value'], 41)
        self.assertIsNone(result['right']['value'])
        self.assertEqual(result['status'], 'needs_visual_review')

    def test_ocr_output_is_scaled_to_actual_image_and_never_dispatched(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'screen.png'
            Image.new('RGB', (400, 240), 'white').save(path)
            engine = lambda _: SimpleNamespace(txts=['Pause'], scores=[0.99],
                        boxes=[[[300, 0], [450, 0], [450, 40], [300, 40]]])
            result = ocr_image(path, engine)
            self.assertEqual(result['spans'][0]['bbox'], [300, 0, 400, 40])
            self.assertEqual(result['width'], 400)
            self.assertIn('unconfirmed', result['warning'])

    def test_frame_difference_distinguishes_rotation_and_pixel_change(self):
        with tempfile.TemporaryDirectory() as directory:
            first, second = Path(directory) / 'a.png', Path(directory) / 'b.png'
            Image.new('RGB', (400, 240), 'white').save(first)
            Image.new('RGB', (400, 240), 'black').save(second)
            self.assertEqual(changed_screen(first, second)['mean_pixel_difference'], 255)
            Image.new('RGB', (240, 400), 'white').save(second)
            self.assertTrue(changed_screen(first, second)['orientation_or_size_changed'])


if __name__ == '__main__':
    unittest.main()
