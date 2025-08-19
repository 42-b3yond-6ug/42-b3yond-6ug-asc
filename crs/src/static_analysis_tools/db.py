from sqlalchemy import Boolean, ForeignKey, Text, create_engine, Column, Integer, String, ForeignKey, Index, Integer, \
    String, Text, UniqueConstraint
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column
from sqlalchemy.orm import sessionmaker
import os

from helper import log

# Define the base model
Base = declarative_base()


# Define the Resource model

class SUFT(Base):
    __tablename__ = 'SUFT'

    id: Mapped[int] = Column(Integer, primary_key=True, autoincrement=True)
    cp_name: Mapped[str] = Column(String(255))
    harness_id: Mapped[str] = Column(String(255))
    harness_name: Mapped[str] = Column(String(255))
    commit_id: Mapped[str] = Column(String(255), default="NOT_FOUND")
    slicing_results: Mapped[str] = Column(String(4096))

    def __repr__(self):
        return (f"<SUFT(id={self.id}, cp_name='{self.cp_name}', harness_id='{self.harness_id}', "
                f"harness_name='{self.harness_name}', commit_id='{self.commit_id}', "
                f"slicing_results='{self.slicing_results}')>")


def get_db_conn_str():
    # Database connection URL
    db_host = os.getenv('MYDB_HOST').replace('tcp://', '')
    db_user = 'user'
    db_pass = 'password'
    db_name = 'db'
    connection_string = f'mysql+pymysql://{db_user}:{db_pass}@{db_host}/{db_name}?charset=utf8mb4'
    return connection_string


def insert_suft_row(cp_name, harness_id, harness_name, commit_id="NOT_FOUND", slicing_results=""):
    session = Session()
    try:
        new_suft = SUFT(
            cp_name=cp_name,
            harness_id=harness_id,
            harness_name=harness_name,
            commit_id=commit_id,
            slicing_results=slicing_results
        )
        session.add(new_suft)
        session.commit()
        log.success(f"Inserted: {new_suft}")
    except Exception as e:
        session.rollback()
        log.error(f"Error inserting SUFT row: {e}")
    finally:
        session.close()


# Create engine
engine = create_engine(get_db_conn_str(), echo=True)

# Create a session
Session = sessionmaker(bind=engine)
# session = Session()

# Create table
try:
    with engine.connect() as connection:
        Base.metadata.create_all(engine)
except Exception as e:
    log.error(f"Error on Creating Table: {e}")
