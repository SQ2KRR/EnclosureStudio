"""Bryły komory bateryjnej. Zamek nie przenosi przewodów; krążek stykowy jest osobny."""
import math
import Part
from FreeCAD import Vector as W
from .prymitywy import oczysc
from enclosure_studio.jezyk import T

def walec(r, h, z=0, x=0, y=0):
    return Part.makeCylinder(r, h, W(x,y,z))

def pierscien(r0, r1, h, z):
    return walec(r1,h,z).cut(walec(r0,h+0.2,z-0.1))

def sektor(r0, r1, h, z, kat, zakres):
    s = Part.makeCylinder(r1,h,W(0,0,z),W(0,0,1),zakres).cut(walec(r0,h+0.2,z-0.1))
    s.rotate(W(),W(0,0,1),kat)
    return s

def _helisa(r0,r1,skok,dl,z,polowa):
    # Profil trapezowy w płaszczyźnie osiowej; identyczna faza dla obu części.
    sciezka = Part.makeHelix(skok, dl, r0)
    sciezka.translate(W(0,0,z))
    profil = [W(r0-0.15,0,z-polowa), W(r1,0,z-polowa*0.45),
              W(r1,0,z+polowa*0.45),W(r0-0.15,0,z+polowa)]
    s = Part.Wire(sciezka.Edges).makePipeShell([Part.makePolygon(profil+[profil[0]])],True,True)
    return s

def zbuduj(p):
    p.sprawdz()
    r, rz, z, h, l = p.r, p.r_zew, p.z_zamka, p.dl_zamka, p.luz_zamka
    rb = p.r_zamka
    korpus = walec(rz,p.czolo).cut(walec(r,p.czolo-p.dno+0.1,p.dno))
    korpus = korpus.cut(walec(rb,h+0.1,z))
    # Wiertło przewodu ujemnego przechodzi przez dno; gniazdo podstawy styku.
    korpus = korpus.cut(walec(p.przewod/2,p.dno+0.1,-0.05))
    korpus = korpus.cut(walec(p.styk/2,p.glebokosc_styku+0.05,p.dno-p.glebokosc_styku))
    # Poza światłem ogniw: osobny kanał powrotny w ściance, pod zamkiem.
    rw = p.przewod/2
    x = r + rw + 0.9
    korpus = korpus.cut(walec(rw,p.z_styku+2.6,-0.05,x))
    korpus = korpus.cut(Part.makeCylinder(rw,x-r+rw+0.4,W(r-rw-0.2,0,p.z_styku+1.4),W(1,0,0)))
    # Korek ma własny kołnierz oporowy. Krążek stykowy nie obraca się z korkiem.
    korek = walec(rb-l,h,p.z_zamka).fuse(walec(rz,4,p.czolo))
    if p.zamkniecie == "gwint":
        # Dwa zgodne zwoje z luzem osiowym i promieniowym.
        m = _helisa(rb-l,rb+0.65,p.skok,4.0,z+1.7,0.42)
        f = _helisa(rb,rb+0.65+l,p.skok,6.8,z+1.7,0.42+l)
        korek = korek.fuse(m)
        korpus = korpus.cut(f)
    else:
        # Dwa występy; po wsunięciu w kieszenie czołowe obrót o 45° do ogranicznika.
        for kat in (0,180):
            korek = korek.fuse(sektor(rb-l-0.2,rb+0.8,1.8,z+1.1,kat+45,20))
            korpus = korpus.cut(sektor(rb-0.1,rb+0.8+l,h+0.2,z,kat-4,28))
            korpus = korpus.cut(sektor(rb-0.1,rb+0.8+l,1.8+2*l,z+1.1-l,kat-4,73))
    if p.oring:
        q = p.r_oring
        korek = korek.cut(pierscien(q-p.szer_rowka/2,q+p.szer_rowka/2,p.gleb_rowka+0.05,p.czolo-0.05))
    if p.uchwyt == "moneta":
        szer = min(18,2*rz-4)
        korek = korek.cut(Part.makeBox(szer,2.2,2.25,W(-szer/2,-1.1,p.czolo+1.8)))
    elif p.uchwyt == "uchwyt":
        korek = korek.fuse(Part.makeBox(1.3*rz,5,5,W(-0.65*rz,-2.5,p.czolo+3.9)))
    else:
        for i in range(max(12,round(2*math.pi*rz/4))):
            a=2*math.pi*i/max(12,round(2*math.pi*rz/4))
            korek=korek.cut(walec(1,4.2,p.czolo-0.1,(rz+0.3)*math.cos(a),(rz+0.3)*math.sin(a)))
    # Osobny izolator z kieszenią na blaszkę i rowkiem na przewód.
    # Dwa płaskie miejsca na obwodzie umożliwiają podważenie przy wymianie ogniw.
    kr = r-0.25
    plyta = walec(kr,3.2,p.z_styku)
    plyta = plyta.cut(walec(p.styk/2,p.glebokosc_styku+0.05,p.z_styku-0.05))
    plyta = plyta.cut(Part.makeBox(kr+0.2,p.przewod, p.glebokosc_styku+p.przewod/2,
                                   W(0,-p.przewod/2,p.z_styku-0.05)))
    for znak in (-1,1):
        plyta=plyta.cut(walec(1.2,3.4,p.z_styku-0.1,0,znak*kr))
    wynik = {"Korpus":korpus,"Korek":korek,"Izolator_styku":plyta}
    for nazwa,b in wynik.items():
        wynik[nazwa]=oczysc(b,nazwa)
        if len(wynik[nazwa].Solids)!=1:
            raise ValueError(T("{0}: część nie jest pojedynczą bryłą.").format(T(nazwa)))
    for a,b in (("Korpus","Korek"),("Korpus","Izolator_styku"),("Korek","Izolator_styku")):
        if wynik[a].common(wynik[b]).Volume > 0.02:
            raise ValueError(T("{0} i {1}: bryły przenikają się. Sprawdź wymiary i luz zamka.").format(T(a), T(b)))
    return wynik
