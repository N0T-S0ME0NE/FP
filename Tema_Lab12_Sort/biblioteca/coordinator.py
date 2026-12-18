import os
from .controller import Controller
from .repository import BookRepository,ClientRepository,RentalRepository
from .repository_fisier import FileBookRepository,FileClientRepository,FileRentalRepository

class ApplicationCoordinator:
    def __init__(self,storage_type="memory",data_directory=None):
        self._storage_type=storage_type
        if data_directory is None:
            data_directory=os.path.join(os.path.dirname(os.path.dirname(__file__)),"date")
        self._data_directory=data_directory

    def create_controller(self):
        if self._storage_type=="memory":
            repositories=(BookRepository(),ClientRepository(),RentalRepository())
        elif self._storage_type=="file":
            repositories=(
                FileBookRepository(os.path.join(self._data_directory,"carti.txt")),
                FileClientRepository(os.path.join(self._data_directory,"clienti.txt")),
                FileRentalRepository(os.path.join(self._data_directory,"inchirieri.txt")),
            )
        else:
            raise ValueError("Tipul de stocare trebuie să fie 'memory' sau 'file'")
        return Controller(*repositories)

    def run(self):
        from .interfata import Console
        Console(self.create_controller()).run()