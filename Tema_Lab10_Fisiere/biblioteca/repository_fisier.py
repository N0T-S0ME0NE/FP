import csv
import os
from .domeniu import ValidationError,create_book,create_client,create_rental
from .repository import BookRepository,ClientRepository,RentalRepository,RepositoryError

class FileRepository:
    def __init__(self,file_path):
        self._file_path=file_path

    def _read_rows(self):
        if not os.path.exists(self._file_path):
            return []
        with open(self._file_path,"r",newline="",encoding="utf-8") as file:
            return list(csv.reader(file))

    def _write_rows(self,rows):
        directory=os.path.dirname(os.path.abspath(self._file_path))
        os.makedirs(directory,exist_ok=True)
        with open(self._file_path,"w",newline="",encoding="utf-8") as file:
            writer=csv.writer(file)
            writer.writerows(rows)

class FileBookRepository(BookRepository,FileRepository):
    def __init__(self,file_path):
        BookRepository.__init__(self)
        FileRepository.__init__(self,file_path)
        for line_number,row in enumerate(self._read_rows(),1):
            if len(row)!=4:
                raise RepositoryError("Date invalide în "+self._file_path+" la linia "+str(line_number))
            try:
                book=create_book(int(row[0]),row[1],row[2],row[3])
                BookRepository.add(self,book)
            except (ValueError,ValidationError,RepositoryError) as error:
                raise RepositoryError("Date invalide în "+self._file_path+" la linia "+str(line_number)) from error

    def add(self,book):
        BookRepository.add(self,book)
        self._save()

    def remove(self,item_id):
        item=BookRepository.remove(self,item_id)
        self._save()
        return item

    def update(self,book):
        BookRepository.update(self,book)
        self._save()

    def _save(self):
        self._write_rows(
            (book.get_id(),book.get_title(),book.get_description(),book.get_author())
            for book in self._items
        )

class FileClientRepository(ClientRepository,FileRepository):
    def __init__(self,file_path):
        ClientRepository.__init__(self)
        FileRepository.__init__(self,file_path)
        for line_number,row in enumerate(self._read_rows(),1):
            if len(row)!=3:
                raise RepositoryError("Date invalide în "+self._file_path+" la linia "+str(line_number))
            try:
                client=create_client(int(row[0]),row[1],row[2])
                ClientRepository.add(self,client)
            except (ValueError,ValidationError,RepositoryError) as error:
                raise RepositoryError("Date invalide în "+self._file_path+" la linia "+str(line_number)) from error

    def add(self,client):
        ClientRepository.add(self,client)
        self._save()

    def remove(self,item_id):
        item=ClientRepository.remove(self,item_id)
        self._save()
        return item

    def update(self,client):
        ClientRepository.update(self,client)
        self._save()

    def _save(self):
        self._write_rows(
            (client.get_id(),client.get_name(),client.get_cnp())
            for client in self._items
        )

class FileRentalRepository(RentalRepository,FileRepository):
    def __init__(self,file_path):
        RentalRepository.__init__(self)
        FileRepository.__init__(self,file_path)
        for line_number,row in enumerate(self._read_rows(),1):
            if len(row)!=3 or row[2] not in ("0","1"):
                raise RepositoryError("Date invalide în "+self._file_path+" la linia "+str(line_number))
            try:
                rental=create_rental(int(row[0]),int(row[1]))
                if row[2]=="1":
                    rental.mark_returned()
                RentalRepository.add(self,rental)
            except (ValueError,ValidationError,RepositoryError) as error:
                raise RepositoryError("Date invalide în "+self._file_path+" la linia "+str(line_number)) from error

    def add(self,rental):
        RentalRepository.add(self,rental)
        self._save()

    def mark_returned(self,book_id):
        rental=RentalRepository.mark_returned(self,book_id)
        if rental is not None:
            self._save()
        return rental

    def remove_by_book(self,book_id):
        RentalRepository.remove_by_book(self,book_id)
        self._save()

    def remove_by_client(self,client_id):
        RentalRepository.remove_by_client(self,client_id)
        self._save()

    def _save(self):
        self._write_rows(
            (rental.get_client_id(),rental.get_book_id(),int(rental.is_returned()))
            for rental in self._rentals
        )