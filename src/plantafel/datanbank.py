import sqlanydb
import os
from dotenv import load_dotenv

load_dotenv()

os.add_dll_directory(r"C:\Program Files\SQL Anywhere 17\Bin64")
os.environ["SQLANY_API_DLL"] = r"C:\Program Files\SQL Anywhere 17\Bin64\dbcapi.dll"

    
def erstelle_verbindung(name=None, password=None, machine=None, database=None, adress=None):
    return sqlanydb.connect(
        uid=name or os.getenv("USER_NAME"),
        pwd=password or os.getenv("PASSWORD"),
        eng=machine or os.getenv("MACHINE"),
        dbn=database or os.getenv("DATABASE"),
        host=adress or os.getenv("ADRESS")
    )
    

def fertigungsplanung_abfragen(name=None, password=None, machine=None, database=None, adress=None):
    conn = erstelle_verbindung(name=name, password=password, machine=machine, database=database, adress=adress)
    cursor = conn.cursor()

    cursor.execute("Select art.artnr FROM art")
    datensatz = cursor.fetchall()
            
    cursor.close()
    conn.close()
    return datensatz

def pmprofile_abfragen(name=None, password=None, machine=None, database=None, adress=None):
    conn = erstelle_verbindung(name=name, password=password, machine=machine, database=database, adress=adress)
    cursor = conn.cursor()

    cursor.execute("Select id, bez FROM pm_profil ORDER BY bez")
    datensatz = cursor.fetchall()
            
    cursor.close()
    conn.close()
    return datensatz

def kostenstellen_abfragen(name=None, password=None, machine=None, database=None, adress=None):
    conn = erstelle_verbindung(name=name, password=password, machine=machine, database=database, adress=adress)
    cursor = conn.cursor()

    cursor.execute(
        """
                   SELECT
                        p.profil_id,
                        p.lfdnr,
                        p.kst_id,
                        k.bez1 AS kst_bez,
                        k.status AS kst_status,
                        k.typ AS kst_typ
                    FROM pm_profilpos p
                    INNER JOIN kst k
                        ON p.kst_id = k.id
                    ORDER BY
                        p.profil_id,
                        p.lfdnr
        """
    )
    datensatz = cursor.fetchall()
            
    cursor.close()
    conn.close()
    return datensatz

datensatz = pmprofile_abfragen()

for daten in datensatz:
    print(daten)