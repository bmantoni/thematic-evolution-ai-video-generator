import tempfile
from pathlib import Path
import unittest

from PIL import Image

from tools.hybrid.providers.ltx import graph_for_shot, package


def template():
    data = {str(k): {'inputs': {}} for k in [3,5,8,20]}
    data['5']['inputs']['frame_rate']=24
    data['8']['inputs']['length']=97
    data['6']=dict(class_type='LoadImage', inputs=dict(image='start'))
    for k in ['3','5','8','20']:
        data[k]['class_type']='stub'
    return data


class Packages(unittest.TestCase):
    def test_both_passes(self):
        base=template()
        base['31']=dict(class_type='LoadImage',inputs={})
        for k, strength in [('34', .7),('35', 1.)]:
            base[k]=dict(class_type='LTXVAddGuide',inputs=dict(strength=strength,frame_idx=-1))
        g=graph_for_shot(base,dict(guide_frames=[0,32,48,56,72,96], direction='Open'),2)
        for k, strength in [('34', .7),('35', 1.)]:
            for timestamp in [72,56,48,32]:
                p=g[k]['inputs']
                k=p['positive'][0]
                self.assertEqual(p['negative'],[k,1])
                self.assertEqual(p['latent'],[k,2])
                self.assertEqual(g[k]['inputs']['frame_idx'],timestamp)
                self.assertEqual(g[k]['inputs']['strength'],strength)
        self.assertNotIn('100',base)

    def test_single_endpoint(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            for height in [1008,1024]:
                Image.new('RGB',(1792,height),'red').save(p/'a.png')
                files=package(p/str(height),template(),dict(guide_frames=[0], direction='Drift'),1,[p/'a.png'])
                self.assertEqual(set(files), {'workflow-api.json','start.png'})
                with Image.open(p/str(height)/'inputs/start.png') as ins:
                    self.assertEqual(ins.size,(1792,1024))

    def test_wrong_graph_or_positions(self):
        for times in [[0,96],[0,19,96],[0,8,8,96],[8]]:
            with self.assertRaises(ValueError):
                graph_for_shot(template(),dict(guide_frames=times,direction='Open'),0)
