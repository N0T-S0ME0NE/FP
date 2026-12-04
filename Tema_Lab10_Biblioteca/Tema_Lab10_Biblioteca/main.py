import os
from biblioteca.coordinator import SettingsError,read_settings,create_controller
from biblioteca.repository import RepositoryError
from biblioteca.interfata import Console

def main():
    folder=os.path.dirname(os.path.abspath(__file__))
    try:
        settings=read_settings(os.path.join(folder,"settings.properties"))
        controller=create_controller(settings,folder)
    except (SettingsError,RepositoryError) as error:
        print("Eroare la pornire: "+str(error))
        return
    console=Console(controller)
    console.run()
main()