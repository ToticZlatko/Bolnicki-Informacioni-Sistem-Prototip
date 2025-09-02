USE `BIS`;

INSERT INTO Uloga (naziv) VALUES ('administrator'), ('direktor'), ('doktor'), ('medicinska sestra'), ('medicinski tehničar');

START TRANSACTION;
INSERT INTO Osoba (ime, prezime, JMBG) VALUES ('Root', 'Admin', '0000000000000');
INSERT INTO Radnik (plata, osobaID) VALUES (0, (Select id From Osoba Where JMBG = '0000000000000'));
INSERT INTO Korisnicki_racun (id, lozinka, ulogaID, radnikID) VALUES ('root-admin', 'password', 1, 1);
COMMIT;

START TRANSACTION;
INSERT INTO Osoba (ime, prezime, JMBG, datumRodjenja) VALUES ('Zlatko', 'Totić', '0000000000001', '2000-10-14');
INSERT INTO Radnik (plata, osobaID) VALUES (1200, (Select id From Osoba Where JMBG = '0000000000001'));
INSERT INTO Korisnicki_racun (id, lozinka, ulogaID, radnikID) VALUES ('zlatko123', 'lozinka', 3, 2);
COMMIT;

DROP PROCEDURE IF EXISTS generate_fake_workers;

DELIMITER //
CREATE PROCEDURE generate_fake_workers(IN total INT)
BEGIN
	DECLARE i INT DEFAULT 0;
    DECLARE uuid CHAR(36);
    DECLARE start_date DATE;
    DECLARE end_date DATE;
    
    SET start_date = '1960-01-01';
    SET end_date = '2005-12-31';
    
    WHILE i < total DO
		SET uuid = UUID();
		INSERT INTO Osoba (id, ime, prezime, JMBG, datumRodjenja)
        VALUES (
			uuid,
			CONCAT('Ime', FLOOR(1 + RAND() * 500)),
            CONCAT('Prezime', FLOOR(1 + RAND() * 500)),
            LPAD(FLOOR(RAND() * 10000000000000), 13, '0'),
            DATE_ADD(start_date, INTERVAL FLOOR(RAND() * DATEDIFF(end_date, start_date)) DAY)
		);
        INSERT INTO Radnik (plata, osobaID) 
        VALUES (i, uuid);
        
        INSERT INTO Korisnicki_racun (lozinka, ulogaID, radnikID) 
        VALUES (CONCAT('lozinka-', FLOOR(1 + RAND() * 1000)), 3, (SELECT id FROM Radnik WHERE osobaID = uuid));
        
		SET i = i + 1;
	END WHILE;
END;
//
DELIMITER ;

DROP PROCEDURE IF EXISTS generate_fake_patients;

DELIMITER //
CREATE PROCEDURE generate_fake_patients(IN total INT)
BEGIN
	DECLARE i INT DEFAULT (0);
    DECLARE uuid CHAR(36);
    DECLARE ssn CHAR(13);
    
	DECLARE start_date DATE DEFAULT('1960-01-01');
    DECLARE end_date DATE DEFAULT('2005-12-31');
    
    WHILE i < total DO
		SET uuid = UUID();
        SET ssn = LPAD(FLOOR(RAND() * 10000000000000), 13, '0');
        IF NOT EXISTS (
			SELECT 1 FROM Osoba WHERE id = uuid AND JMBG = ssn
        ) THEN 
			INSERT INTO Osoba (id, ime, prezime, JMBG, datumRodjenja, adresaStanovanja)
			VALUES (
				uuid,
				CONCAT('Ime', FLOOR(1 + RAND() * 500)),
				CONCAT('Prezime', FLOOR(1 + RAND() * 500)),
				ssn,
				DATE_ADD(start_date, INTERVAL FLOOR(RAND() * DATEDIFF(end_date, start_date)) DAY),
                CONCAT('Neka ulica', FLOOR(1 + RAND() * 500))
			);
		INSERT INTO ZdravstveniKarton (osobaID, osiguranje)
        VALUES (uuid, 'N/A');
        END IF;
        SET i = i + 1;
    END WHILE;
END;
//
DELIMITER ;

INSERT INTO Odjel (naziv) 
VALUES ('Interna medicina'), ('Psihijatrija'), ('Dermatovenerologija'), ('Onkologija'), ('Nuklearna medicina'), ('Pedijatrija');

DROP PROCEDURE IF EXISTS generate_random_num;

DELIMITER //
CREATE PROCEDURE generate_random_num(IN lowest INT, IN highest INT, OUT result INT)
BEGIN
	DECLARE temp INT;
	SET lowest = ABS(lowest);
    SET highest = ABS(highest);
	IF lowest > highest THEN
		SET temp = highest;
        SET highest = lowest;
        SET lowest = highest;
	END IF;
	SET result = FLOOR(lowest + RAND() * highest);
END;
//
DELIMITER ;

#CALL generate_random_num(1, 10, @random_num);
#SELECT  @random_num;

DROP PROCEDURE IF EXISTS generate_rooms;
DELIMITER //
CREATE PROCEDURE generate_rooms(IN department_total INT)
BEGIN
	DECLARE i INT DEFAULT (1);
    DECLARE j INT DEFAULT (1);
    DECLARE max_departments INT;
    SELECT MAX(id) INTO max_departments FROM Odjel;
    WHILE i <= max_departments DO
		SET j = 1;
		WHILE j <= department_total DO
			CALL generate_random_num(1, 5, @random_num);
			INSERT INTO Soba (brojSobe, kapacitet, brojZauzetihKreveta, odjelID)
            VALUES (j, @random_num, 0, i);
            SET j = j + 1;
		END WHILE;
		SET i = i + 1;
	END WHILE;
END;
//
DELIMITER ;

CALL generate_fake_workers(5);
CALL generate_fake_patients(40);
CALL generate_rooms(10);