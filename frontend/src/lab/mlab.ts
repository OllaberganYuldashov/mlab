/**
 * LAB-04: `mlab` yordamchi moduli (Python manbasi) — laboratoriya worker'i va stlite ilovasi (ADR-0008) uchun bitta manba.
 * `mlab.load("nomi")` talabaning o'z sessiyasi bilan `/api/datasets/<nom>/file` ni sinxron XHR bilan oladi (faqat worker'da).
 */
export const MLAB_PY = `"""MLab platformasi yordamchilari: mlab.load('iris')"""
import io, re


def load(name):
    """Platformadagi datasetni pandas DataFrame sifatida yuklaydi: df = mlab.load("iris")."""
    if not isinstance(name, str) or not re.fullmatch(r"[a-z0-9_]{1,64}", name):
        raise ValueError("Dataset nomi kichik harf, raqam va _ dan iborat (masalan, 'iris').")
    import pandas as pd
    from js import XMLHttpRequest
    req = XMLHttpRequest.new()
    req.open("GET", f"/api/datasets/{name}/file", False)
    req.send(None)
    if req.status == 404:
        raise FileNotFoundError(f"'{name}' dataseti topilmadi. Ro'yxat: Datasetlar sahifasi.")
    if req.status != 200:
        raise ConnectionError(f"Datasetni yuklab bo'lmadi (HTTP {req.status}).")
    return pd.read_csv(io.StringIO(req.responseText))
`;
