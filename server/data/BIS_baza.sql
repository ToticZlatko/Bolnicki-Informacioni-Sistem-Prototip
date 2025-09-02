DROP DATABASE IF EXISTS `BIS`;
CREATE DATABASE IF NOT EXISTS `BIS`;
USE `BIS`;

CREATE TABLE `Osoba`(
	id CHAR(36) PRIMARY KEY DEFAULT (UUID()),
    ime NVARCHAR(60) NOT NULL,
    prezime NVARCHAR(60) NOT NULL,
    JMBG CHAR(13) UNIQUE NOT NULL,
    spol ENUM('Muški', 'Ženski', 'Drugo') DEFAULT ('Drugo'),
    datumRodjenja DATETIME,
    adresaStanovanja NVARCHAR(100),
    email NVARCHAR(100),
    brojTelefona varchar(14)
);

CREATE TABLE `ZdravstveniKarton`(
	brojKartona INT AUTO_INCREMENT PRIMARY KEY,
    osobaID CHAR(36) NOT NULL,
    osiguranje NVARCHAR(60) DEFAULT ('N/A'),
    odobren TINYINT(1) DEFAULT (0),
    
    FOREIGN KEY (osobaID) REFERENCES Osoba(id)
);

CREATE TABLE `Uloga`(
	id INT AUTO_INCREMENT PRIMARY KEY,
    naziv nvarchar(40) UNIQUE NOT NULL
);

CREATE TABLE `Radnik`(
	id INT AUTO_INCREMENT PRIMARY KEY,
    osobaID char(36) UNIQUE,
    datumZaposlenja DATETIME DEFAULT CURRENT_TIMESTAMP,
    plata FLOAT NOT NULL,
    
    FOREIGN KEY (osobaID) REFERENCES Osoba(id)
);

CREATE TABLE `Korisnicki_racun`(
	id char(10) PRIMARY KEY DEFAULT (LEFT(UUID(), 10)),
    radnikID INT UNIQUE,
    lozinka char(40) NOT NULL,
    ulogaID INT,
    
    FOREIGN KEY (radnikID) REFERENCES Radnik(id),
    FOREIGN KEY (ulogaID) REFERENCES Uloga(id)
);

CREATE TABLE `Radnik_uloga`(
	radnikID INT NOT NULL,
    ulogaID INT NOT NULL,
    
    CONSTRAINT PK_Radnik_Uloga PRIMARY KEY (radnikID, ulogaID),
    FOREIGN KEY (radnikID) REFERENCES Radnik(id),
    FOREIGN KEY (ulogaID) REFERENCES Uloga(id)
);

CREATE TABLE `Specijalizacija`(
	id INT AUTO_INCREMENT PRIMARY KEY,
    naziv nvarchar(40) NOT NULL
);

CREATE TABLE `Doktor_specijalizacija`(
	specijalizacijaID INT NOT NULL,
    radnikID INT NOT NULL,
    
    CONSTRAINT PK_Doktor_Specijalizacija PRIMARY KEY (specijalizacijaID, radnikID),
    FOREIGN KEY (specijalizacijaID) REFERENCES Specijalizacija(id),
    FOREIGN KEY (radnikID) REFERENCES Radnik(id)
);

CREATE TABLE `Pregled`(
	pregledID INT AUTO_INCREMENT PRIMARY KEY,
    datumPregleda DATETIME DEFAULT CURRENT_TIMESTAMP,
    hitnost ENUM('rutina', 'hitno') DEFAULT('rutina'),
    doktorID CHAR(10) NOT NULL,

    dijagnoza_opis NVARCHAR(10000) NOT NULL,
    sifraDijagnoze NVARCHAR(30) NULL,
    brojKartona INT NOT NULL,
    
    FOREIGN KEY (brojKartona) REFERENCES ZdravstveniKarton(brojKartona),
    FOREIGN KEY (doktorID) REFERENCES Korisnicki_racun(id)
);

CREATE TABLE `Odjel`(
	id INT AUTO_INCREMENT PRIMARY KEY,
    naziv NVARCHAR(40) NOT NULL
);

CREATE TABLE `Soba` (
	id INT AUTO_INCREMENT PRIMARY KEY,
    brojSobe INT,
    kapacitet INT NOT NULL,
    brojZauzetihKreveta INT NOT NULL,
    odjelID INT NOT NULL,
    
    FOREIGN KEY (odjelID) REFERENCES Odjel(id)
);

CREATE TABLE `Pacijent_Profil` (
	id INT AUTO_INCREMENT PRIMARY KEY,
    brojKartona INT NOT NULL,
    datumPrijema DATETIME DEFAULT CURRENT_TIMESTAMP,
    datumOdjave DATETIME NULL,
    
    razlogSmjestaja nvarchar(1000),
    doktorID CHAR(10) NOT NULL,
    sobaID INT NOT NULL,
    
    FOREIGN KEY (brojKartona) REFERENCES ZdravstveniKarton(brojKartona),
    FOREIGN KEY (doktorID) REFERENCES Korisnicki_racun(id),
    FOREIGN KEY (sobaID) REFERENCES Soba(id)
);

CREATE TABLE `Termin`(
	id INT AUTO_INCREMENT PRIMARY KEY,
    datum_vrijeme DATETIME DEFAULT CURRENT_TIMESTAMP,
    brojKartona INT NOT NULL,
    doktorID CHAR(10) NOT NULL,
    hitnost ENUM('rutina', 'hitno') DEFAULT('rutina'),
    status_t ENUM('Zakazan', 'Završen', 'Propušten', 'Otkazan') DEFAULT ('Zakazan'),
    
    FOREIGN KEY (doktorID) REFERENCES Korisnicki_racun(id),
    FOREIGN KEY (brojKartona) REFERENCES ZdravstveniKarton(brojKartona)
);