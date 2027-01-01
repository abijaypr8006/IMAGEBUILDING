import json
import unittest

from prompts import prepare, unpack, VIDEO, IMAGE
from scene import suggest
from agent import PORT, HOST, TYPES, WEB
from desktop import URL


class PromptTests(unittest.TestCase):
    def setUp(self):
        self.data = dict(mode='video',text='Rain falls on the highway',
                         options=dict(seconds='8',ratio='16:9',movement='Dolly in',position='Low angle'))

    def test_video_fields(self):
        payload = prepare(self.data)
        keys = payload['response_format']['json_schema']['schema']['required']
        self.assertEqual(keys,list(VIDEO))
        self.assertIn('Camera placement',keys)
        self.assertIn('Camera movement',keys)
        self.assertIn('Physics and continuity',keys)
        self.assertIn('Dolly in',json.dumps(payload))

    def test_image_ignores_motion(self):
        payload = prepare(dict(self.data,mode='image'))
        self.assertNotIn('Dolly in',json.dumps(payload))
        self.assertEqual(payload['response_format']['json_schema']['schema']['required'],list(IMAGE))

    def test_upload(self):
        image = 'data:image/jpeg;base64,/9j/2Q=='
        payload = prepare(dict(self.data,text='',image=image))
        part = payload['messages'][-1]['content'][0]
        self.assertEqual(part['image_url']['url'],image)

    def test_bad_inputs(self):
        for problem in [dict(mode='audio'),dict(text=' '),dict(image='file:///image.jpg'),
                        dict(image='https://example.com/a.png'),dict(image='data:image/jpeg;base64,not-an-image'),
                        dict(previous=5),dict(text='a'*6001),dict(options={'ratio':[]} )]:
            with self.subTest(problem=list(problem)):
                with self.assertRaises(ValueError):
                    prepare(dict(self.data,**problem))

    def test_followup(self):
        data = dict(self.data,previous={'Shot':'A crimson taxi'})
        self.assertIn('crimson taxi',json.dumps(prepare(data)))

    def test_response(self):
        fields = {k:'Example sentence.' for k in VIDEO}
        response = {'choices':[{'message':{'content':json.dumps(fields)}}]}
        self.assertIn('8 seconds',unpack(response,self.data)['Shot'])
        with self.assertRaises(RuntimeError):
            unpack(response,dict(self.data,mode='image'))

    def test_scene(self):
        self.assertIn('liquid',suggest('a surfer riding the waves'))
        self.assertIn('transport',suggest('a car driving on a highway'))
        self.assertEqual(suggest(''),[])
        self.assertIn('food',suggest('a cup of coffee and a slice of cake',photo=True))
        self.assertIn('architecture',suggest('city architecture',photo=True))

    def test_interface(self):
        self.assertEqual(URL,f'http://{HOST}:{PORT}')
        for asset in TYPES:
            self.assertTrue((WEB/asset).is_file())
        self.assertNotIn('scene_model.json',TYPES)
        self.assertNotIn('.runtime',TYPES)


if __name__=='__main__':
    unittest.main()
