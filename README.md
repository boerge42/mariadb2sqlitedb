# mariadb2sqlitedb

Ich hatte für Testzwecke eine komfortable Lösung benötigt, um die Tabellen, und deren Inhalte, einer mariaDB in eine sqliteDB zu kopieren. Um ein solches Programm nicht immer wieder neu schreiben zu müssen, sollte es so universell wie möglich, also nicht auf bestimmte definierte Tabellen, deren Abhängigkeiten untereinander etc. festgelegt sein.

Die Geschichte hat ca. eine halbe Stunde ["vibe coding"](https://de.wikipedia.org/wiki/Vibe_Coding) beansprucht. Am mühsamsten war es, dem Copiloten die Geschichte mit dem Datentyp "json" begreiflich zu machen, ausgerechnet den brauchte ich in meinem ursächlichen Anwendungsfall. Rundum ist, nach ein/zwei kleinen manuellen Anpassungen, ein ganz ansehliches Python-Script, sogar mit schicken Fortschrittsbalken, entstanden, für welches ich insgesamt sicherlich "etwas" länger gebraucht hätte....

```
> python3 mariadb2sqlitedb.py 
usage: mariadb2sqlitedb.py [-h] --host HOST --user USER --password PASSWORD --database DATABASE --sqlite SQLITE

Kopiert alle Tabellen und Inhalte von einer MariaDB-Datenbank in eine SQLite-Datenbank (inkl. Primärschlüssel, Indizes, Fremdschlüssel und erweiterten Datentypen).

options:
  -h, --help           show this help message and exit
  --host HOST          MariaDB Host (z. B. localhost oder IP-Adresse)
  --user USER          MariaDB Benutzername
  --password PASSWORD  MariaDB Passwort
  --database DATABASE  Name der MariaDB-Datenbank
  --sqlite SQLITE      Zieldatei für die SQLite-Datenbank (z. B. kopie.sqlite)

> python3 mariadb2sqlitedb.py --host nanotuxedo --user uppsi --password puhh --database drive_control --sqlite drive_control.db
Tabellen werden kopiert: 100%|█████████████████████████████████████████████████████████████████████████████| 3/3 [02:07<00:00, 42.45s/it]
Kopie abgeschlossen mit Primärschlüsseln, Indizes, Fremdschlüsseln und erweiterten Datentypen!                                                                                  
>

```


---
Uwe Berger; 2026