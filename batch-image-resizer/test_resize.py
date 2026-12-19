from pathlib import Path
from PIL import Image
import resize_images as r

def make(folder: Path):
    folder.mkdir()
    Image.new("RGB", (1000, 500), "red").save(folder / "a.jpg")
    Image.new("RGBA", (400, 800), (0, 0, 255, 128)).save(folder / "b.png")
    Image.new("RGB", (600, 600), "green").save(folder / "c.webp")
    (folder / "notes.txt").write_text("skip me")

def test_keep_aspect(tmp_path):
    src, out = tmp_path / "in", tmp_path / "out"; make(src)
    assert r.main([str(src), str(out), "--width", "500", "--height", "500"]) == 0
    assert Image.open(out / "a.jpg").size == (500, 250)
    assert Image.open(out / "b.png").size == (250, 500)
    assert Image.open(out / "c.webp").size == (500, 500)
    assert not (out / "notes.txt").exists()
    assert Image.open(src / "a.jpg").size == (1000, 500)  # original untouched

def test_exact_and_no_overwrite(tmp_path):
    src, out = tmp_path / "in", tmp_path / "out"; make(src)
    r.main([str(src), str(out), "--width", "300", "--height", "200", "--no-keep-aspect"])
    r.main([str(src), str(out), "--width", "300", "--height", "200", "--no-keep-aspect"])
    assert Image.open(out / "a.jpg").size == (300, 200)
    assert (out / "a_1.jpg").exists()

def test_same_folder_refused(tmp_path):
    src = tmp_path / "in"; make(src)
    assert r.main([str(src), str(src), "--width", "100"]) == 2
