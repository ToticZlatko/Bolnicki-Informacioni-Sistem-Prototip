USE `BIS`;

Select ime, prezime From `Osoba`;

#Ispis radnika
Select kr.id, kr.radnikID, Osoba.ime, Osoba.prezime, Uloga.naziv as 'Uloga', kr.lozinka as 'Lozinka', Radnik.datumZaposlenja as 'Datum zaposlenja'
From Osoba
Inner Join Radnik On Osoba.id = Radnik.osobaID 
Inner Join Korisnicki_racun as kr On kr.radnikID = Radnik.id
Inner Join Uloga on Uloga.id = kr.ulogaID
ORDER BY kr.id ASC;

Select * 
From Osoba 
Inner Join Radnik On Osoba.id = Radnik.osobaID 
Inner Join Korisnicki_racun as kr On kr.radnikID = Radnik.id
Inner Join Uloga on Uloga.id = kr.ulogaID;

Select o.ime, o.prezime, u.naziv 
From Uloga as u 
Inner Join Korisnicki_racun as kr On u.id = kr.ulogaID
Inner Join Radnik as r On kr.radnikID = r.id
Inner Join Osoba as o On o.id = r.osobaID;

Select * From Osoba AS o Inner Join ZdravstveniKarton AS zk ON  o.id = zk.osobaID;

SELECT * FROM Osoba;
SELECT * FROM ZdravstveniKarton;
SELECT * FROM Pregled;
SELECT * FROM Termin;
SELECT * FROM Korisnicki_racun;
SELECT * FROM Uloga;
SELECT * FROM Odjel;
SELECT * FROM Soba;
SELECT * FROM Pacijent_Profil;

SELECT s.id, brojSobe, kapacitet, brojZauzetihKreveta, naziv AS odjel, IF (brojZauzetihKreveta < kapacitet, 'Slobodna', 'Zauzeta') AS status_
FROM Soba AS s 
INNER JOIN Odjel AS o ON o.id = s.odjelID;