# SPDX-License-Identifier: GPL-3.0-only
from pathlib import Path
import sys,unittest,os,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'app'))
from engine import *
import highlights
from unittest.mock import patch

class TestVideo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.dir=Path(cls.tmp.name)
        cls.file=cls.dir/"Beispiel 'ä & 50%.mp4"
        run(ff('-f','lavfi','-i','testsrc2=s=640x180:r=60:d=4','-f','lavfi','-i','sine=frequency=600:duration=4','-c:v','libx264','-c:a','aac',cls.file))
        run(ff('-f','lavfi','-i','testsrc2=s=300x200:r=25:d=3','-c:v','libx264',cls.dir/'still.mp4'))
        cls.a=Clip(probe(cls.file),.1,2.4,title="SaarOSS ' 100% : [1]",fade=True,light=10)
        cls.b=Clip(probe(cls.dir/'still.mp4'),.5,2)
        cls.opts=[next(iter(SIZES)),RATE[0],TYPES[0],QUALITY[1],HW[1]]
        cls.digest=hashlib.sha256(cls.file.read_bytes()).digest()
    @classmethod
    def tearDownClass(cls):
        assert cls.digest==hashlib.sha256(cls.file.read_bytes()).digest()
        cls.tmp.cleanup()
    def test_mint(self):
        self.assertIn('51 Bilder',mint_test(Job()))
    def test_in_out(self):
        left,right=self.a.split(1.0)
        self.assertAlmostEqual(left.dur+right.dur,self.a.dur)
        with self.assertRaises(Problem):self.a.split(0)
        with self.assertRaises(Problem):replace(self.a,volume=-1).validate()
        with self.assertRaises(Problem):seconds('00:70,00')
        self.assertAlmostEqual(seconds(stamp(4023.345,True)),4023.345)
    def test_still(self):
        self.assertTrue(still(self.a,1.3,384,108).startswith(b'\x89PNG'))
    def test_project(self):
        self.assertEqual(restore(project([self.a,self.b],self.opts)),([self.a,self.b],self.opts))
        with self.assertRaises(Problem):restore(project([self.a],self.opts[:-1]+['--help']))
    def test_save(self):
        p=self.dir/'proj.svmint'
        safe_text(p,'1');safe_text(p,'2');self.assertEqual(p.read_text(),'2')
    def test_mp4(self):
        p=self.dir/'mixed.mp4'
        export([self.a,self.b,self.a],self.opts,p,Job())
        m=probe(p)
        self.assertEqual((m.w,m.h,m.fps,m.frames,m.audio),(640,180,60,366,True))
        run(ff('-xerror',*source(str(p)),'-f','null','-'))
        audio=run(ff(*source(str(p)),'-map','0:a:0','-ac',1,'-ar',8000,'-f','s16le','-'))
        self.assertAlmostEqual(len(audio)/16000,6.1,delta=.07)
        self.assertLess(highlights.sound(audio[44000:52000])[0],.001)
        self.assertGreater(highlights.sound(audio[14000:22000])[0],.04)
    def test_untouched(self):
        with self.assertRaises(Problem):export([self.b],self.opts,self.file,Job())
    def test_stop(self):
        p=self.dir/'stop.mp4'
        job=Job(lambda f,t:job.cancel() if f>.005 else None)
        with self.assertRaises(Stop):export([self.b],self.opts,p,job)
        self.assertFalse(p.exists())
        self.assertEqual(list(self.dir.glob('.saaross-*')),[])
    def test_hevc(self):
        p=self.dir/'h265.mp4'
        export([self.b],self.opts[:2]+['HEVC']+self.opts[3:],p,Job())
        m=probe(p)
        self.assertFalse(m.audio)
        self.assertEqual(m.codec,'hevc')
    def test_av1(self):
        p=self.dir/'av1.mp4'
        export([self.b],self.opts[:2]+['AV1']+self.opts[3:],p,Job())
        self.assertEqual(probe(p).codec,'av1')
    def test_preview(self):
        p=self.dir/'preview.mp4'
        export(subset([self.b,self.a],2),self.opts,p,Job(),True)
        m=probe(p)
        self.assertEqual((m.w,m.h,m.frames),(960,540,50))
    def test_battle(self):
        self.assertIsInstance(highlights.detect(self.a,True,True,Job()),list)
        hits=highlights.score([(False,True,True,False,False,True,22)]*5,[],True)
        self.assertEqual(hits[0][2],'Abschusssymbol')
        self.assertEqual(highlights.score([(False,False,False,False,False,False,0)]*16,[],True),[])
    def test_bestof(self):
        c=Clip(replace(self.a.media,duration=720),30,700)
        p=highlights.assemble(c,[(95,30,'A'),(91,36,'B'),(5,650,'C')],15,7,30)
        self.assertEqual(len(p),1)
        self.assertGreaterEqual(p[0].start,30)
        self.assertLessEqual(sum(a.dur for a in p),30)
        self.assertEqual(len(highlights.assemble(c,[(77,300,'D')],15,8,10)),1)
    def test_source(self):
        with self.assertRaises(Problem):canonical('https://example.invalid/video.mp4')
    def test_advice(self):
        with patch('http.client.HTTPConnection') as conn:
            resp=conn.return_value.getresponse.return_value
            resp.status=200
            resp.read.side_effect=[b'{"models":[{"type":"llm","loaded_instances":[{"id":"local"}]}]}',b'{"choices":[{"message":{"content":"Test"}}]}']
            self.assertIn('Test',lm_advice([self.a],self.opts))
            self.assertNotIn('Beispiel',str(conn.mock_calls))
            self.assertNotIn('100%',str(conn.mock_calls))
if __name__=='__main__':unittest.main(verbosity=2)

