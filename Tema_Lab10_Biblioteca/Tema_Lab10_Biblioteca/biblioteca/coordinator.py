import os
from .repository import BookRepository,ClientRepository,RentalRepository
from .repository_fisier import BookFileRepository,ClientFileRepository,RentalFileRepository
from .controller import Controller

class SettingsError(Exception):
    pass

DEFAULT_SETTINGS={
    "repository":"memory",
    "books":"books.txt",
    "clients":"clients.txt",
    "rentals":"rentals.txt",
}

def read_settings(file_name):
    settings=dict(DEFAULT_SETTINGS)
    try:
        with open(file_name,"r",encoding="utf-8") as file:
            lines=file.readlines()
    except FileNotFoundError:
        return settings
    except (OSError,UnicodeDecodeError):
        raise SettingsError("Fișierul de setări nu poate fi citit")
    for line in lines:
        line=line.strip()
        if line=="" or line.startswith("#"):
            continue
        if "=" not in line:
            raise SettingsError("Linie invalidă în setări: "+line)
        key,value=line.split("=",1)
        key=key.strip()
        if key not in DEFAULT_SETTINGS:
            raise SettingsError("Setare necunoscută: "+key)
        settings[key]=value.strip()
    return settings

def create_controller(settings,folder=""):
    if settings["repository"]=="memory":
        return Controller(BookRepository(),ClientRepository(),RentalRepository())
    if settings["repository"]=="file":
        book_repo=BookFileRepository(os.path.join(folder,settings["books"]))
        client_repo=ClientFileRepository(os.path.join(folder,settings["clients"]))
        rental_repo=RentalFileRepository(os.path.join(folder,settings["rentals"]))
        return Controller(book_repo,client_repo,rental_repo)
    raise SettingsError("Valoare invalidă pentru 'repository': "+settings["repository"]+" (se acceptă 'memory' sau 'file')")