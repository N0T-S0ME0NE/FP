import json
from .domeniu import ValidationError,create_book,create_client,create_rental
from .repository import RepositoryError,BookRepository,ClientRepository,RentalRepository

def read_lines(file_name):
    try:
        with open(file_name,"r",encoding="utf-8") as file:
            lines=[]
            for line in file:
                line=line.strip()
                if line!="":
                    lines.append(line)
            return lines
    except FileNotFoundError:
        return []
    except (OSError,UnicodeDecodeError):
        raise RepositoryError("Fișierul "+file_name+" nu poate fi citit")

def write_lines(file_name,lines):
    try:
        with open(file_name,"w",encoding="utf-8") as file:
            for line in lines:
                file.write(line+"\n")
    except OSError:
        raise RepositoryError("Fișierul "+file_name+" nu poate fi scris")

def parse_line(line,file_name,line_number):
    try:
        values=json.loads(line)
    except ValueError:
        raise RepositoryError("Fișier corupt: "+file_name+", linia "+str(line_number))
    if not isinstance(values,list):
        raise RepositoryError("Fișier corupt: "+file_name+", linia "+str(line_number))
    return values

class BookFileRepository(BookRepository):
    def __init__(self,file_name):
        super().__init__()
        self._file_name=file_name
        self._load()

    def _load(self):
        number=0
        for line in read_lines(self._file_name):
            number+=1
            values=parse_line(line,self._file_name,number)
            try:
                book=create_book(*values)
            except (TypeError,ValidationError):
                raise RepositoryError("Fișier corupt: "+self._file_name+", linia "+str(number))
            if self.find_by_id(book.get_id()) is not None:
                raise RepositoryError("Fișier corupt: "+self._file_name+", ID duplicat la linia "+str(number))
            self._items.append(book)

    def _save(self):
        lines=[]
        for book in self._items:
            values=[book.get_id(),book.get_title(),book.get_description(),book.get_author()]
            lines.append(json.dumps(values,ensure_ascii=False))
        write_lines(self._file_name,lines)

class ClientFileRepository(ClientRepository):
    def __init__(self,file_name):
        super().__init__()
        self._file_name=file_name
        self._load()

    def _load(self):
        number=0
        for line in read_lines(self._file_name):
            number+=1
            values=parse_line(line,self._file_name,number)
            try:
                client=create_client(*values)
            except (TypeError,ValidationError):
                raise RepositoryError("Fișier corupt: "+self._file_name+", linia "+str(number))
            if self.find_by_id(client.get_id()) is not None or self.find_by_cnp(client.get_cnp()) is not None:
                raise RepositoryError("Fișier corupt: "+self._file_name+", client duplicat la linia "+str(number))
            self._items.append(client)

    def _save(self):
        lines=[]
        for client in self._items:
            values=[client.get_id(),client.get_name(),client.get_cnp()]
            lines.append(json.dumps(values,ensure_ascii=False))
        write_lines(self._file_name,lines)

class RentalFileRepository(RentalRepository):
    def __init__(self,file_name):
        super().__init__()
        self._file_name=file_name
        self._load()

    def _load(self):
        number=0
        for line in read_lines(self._file_name):
            number+=1
            values=parse_line(line,self._file_name,number)
            if len(values)!=3 or not isinstance(values[2],bool):
                raise RepositoryError("Fișier corupt: "+self._file_name+", linia "+str(number))
            try:
                rental=create_rental(values[0],values[1])
            except ValidationError:
                raise RepositoryError("Fișier corupt: "+self._file_name+", linia "+str(number))
            if values[2]:
                rental.mark_returned()
            self._register(rental)

    def _save(self):
        lines=[]
        for rental in self._rentals:
            values=[rental.get_client_id(),rental.get_book_id(),rental.is_returned()]
            lines.append(json.dumps(values,ensure_ascii=False))
        write_lines(self._file_name,lines)