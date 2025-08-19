import datetime
import time
from sqlalchemy import Boolean, DateTime, ForeignKey, Text, create_engine, Column, Integer, String, ForeignKey, Index, Integer, String, JSON, UniqueConstraint
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import OperationalError, SQLAlchemyError
from sqlalchemy.orm import DeclarativeBase

import os

# Define the base model
# Base = declarative_base()


class Base(DeclarativeBase):
    pass
# Define the Resource model


class Resource(Base):
    __tablename__ = 'Resource'

    ResID = Column(Integer, primary_key=True)
    NumCPU = Column(Integer)
    GBMemory = Column(Integer)
    GBDisk = Column(Integer)
    NumRunningJobs = Column(Integer)
    Desc = Column(String(255))


class ProjectConfig(Base):
    __tablename__ = 'project_config'

    id = Column(Integer, primary_key=True)
    cp_name = Column(String(255), unique=True, nullable=False)
    language = Column(String(255), nullable=False)
    cp_sources = Column(JSON, nullable=False)
    docker_image = Column(String(255), nullable=False)
    sanitizers = Column(JSON, nullable=False)
    harnesses = Column(JSON, nullable=False)

    def __repr__(self):
        return (f"<ProjectConfig(cp_name={self.cp_name}, language={self.language}, "
                f"docker_image={self.docker_image}, cp_sources={self.cp_sources}, "
                f"sanitizers={self.sanitizers}, harnesses={self.harnesses})>")


class BaselinePoV(Base):
    __tablename__ = 'BselinePoV'

    id = Column(Integer, primary_key=True)
    filename = Column(String(4096))
    cp_name = Column(String(255))
    harness_name = Column(String(255))
    ErrlogSample = Column(Text)
    reported = Column(Boolean, default=False)
    PoVReproducible = Column(Boolean, default=False)
    PoVVerified = Column(Boolean, default=False)

    def __repr__(self):
        return (f"<BaselinePoV(id={self.id}, filename={self.filename}, cp_name={self.cp_name}")


class FuzzResult(Base):
    __tablename__ = 'fuzz_result'

    id = Column(Integer, primary_key=True)
    cp_name = Column(String(255), nullable=True)
    harness_id = Column(String(255), nullable=True)
    path_to_crash = Column(String(255), nullable=True)
    sanitizer_report = Column(Text, nullable=True)

    def __repr__(self):
        return (f"<FuzzResult(id={self.id}, cp_name={self.cp_name}, harness_id={self.harness_id}, "
                f"path_to_crash={self.path_to_crash}, sanitizer_report={self.sanitizer_report})>")


class VDS(Base):
    """
    status Field
        ACCEPTED = 0
        NOT_ACCEPTED = 1
        PENDING = 2
    """
    __tablename__ = 'VDS'

    id = Column(Integer, primary_key=True)
    cp_name = Column(String(255))
    filename = Column(String(4096))
    harness_id = Column(String(255))
    harness_name = Column(String(4096))
    commit_id = Column(String(255))
    sanitizer_id = Column(String(255))
    sanitizer_name = Column(String(255), default="NA")
    sanitizer_text = Column(String(255))
    vds_uuid = Column(String(255))
    reported = Column(Boolean, default=False)
    PoVReproducible = Column(Boolean, default=False)
    PoVVerified = Column(Boolean, default=False)
    status = Column(Integer)
    vds_response = Column(Text)

    def __repr__(self):
        return (f"<VDS(id={self.id}, cp_name={self.cp_name}, filename={self.filename}, "
                f"harness_id={self.harness_id}, harness_name={self.harness_name}, "
                f"commit_id={self.commit_id}, sanitizer_id={self.sanitizer_id}, "
                f"sanitizer_name={self.sanitizer_name}, sanitizer_text={self.sanitizer_text}, "
                f"vds_uuid={self.vds_uuid}, reported={self.reported}, PoVReproducible={self.PoVReproducible}, "
                f"PoVVerified={self.PoVVerified}, status={self.status}, vds_response={self.vds_response})>")


class GPReport(Base):
    """
    status Field
        ACCEPTED = 0
        NOT_ACCEPTED = 1
        PENDING = 2
    """
    __tablename__ = 'GP_report'

    id = Column(Integer, primary_key=True)
    gp_uuid = Column(String(255))
    reported = Column(Boolean, default=False)
    pov_id = Column(Integer, ForeignKey('VDS.id'))
    pagt_patch_id = Column(Integer, ForeignKey('pagt_patch.id'))
    # verified by the cAPI
    GPVerified = Column(Boolean, default=False)
    status = Column(Integer)
    gp_response = Column(Text)

    def __repr__(self):
        return (f"<GPReport(id={self.id}, gp_uuid={self.gp_uuid}, reported={self.reported}, "
                f"pov_id={self.pov_id}, pagt_patch_id={self.pagt_patch_id}, GPVerified={self.GPVerified}, "
                f"status={self.status}, gp_response={self.gp_response})>")


class PAGTPoV(Base):
    __tablename__ = "pagt_pov"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    path: Mapped[str] = mapped_column(String(4096))
    sanitizer: Mapped[str] = mapped_column(String(255))
    commit: Mapped[str] = mapped_column(String(255))
    harness: Mapped[str] = mapped_column(String(4096))

    report: Mapped[str] = mapped_column(Text)

    group_id: Mapped[int] = mapped_column(ForeignKey("pagt_pov_group.id"))
    select_count: Mapped[int]
    patched: Mapped[bool]

    vds_id: Mapped[int] = mapped_column(ForeignKey("VDS.id"))

    __table_args__ = (
        Index("idx_group_id", "group_id"),
        Index("idx_select_count", "select_count"),
        Index("idx_patched", "patched"),
        Index("idx_vds_id", "vds_id"),
    )

    def __repr__(self) -> str:
        return f"PoV(id={self.id}, path={self.path}, sanitizer={self.sanitizer}, commit={self.commit}, harness={self.harness}, report={self.report})"


class PAGTPoVGroup(Base):
    __tablename__ = "pagt_pov_group"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    cwe: Mapped[str] = mapped_column(String(255))
    commit: Mapped[str] = mapped_column(String(255))
    report_md5: Mapped[str] = mapped_column(String(255))

    size: Mapped[int]
    select_count: Mapped[int]

    __table_args__ = (
        UniqueConstraint("cwe", "commit", "report_md5"),
        Index("idx_cwe", "cwe"),
        Index("idx_commit", "commit"),
        Index("idx_report_md5", "report_md5"),
        Index("idx_size", "size"),
        Index("idx_select_count", "select_count"),
    )

    def __repr__(self) -> str:
        return f"PoVGroup(id={self.id}, size={self.size}, select_count={self.select_count}, cwe={self.cwe}, commit={self.commit}, report={self.report})"


class PAGTPatch(Base):
    __tablename__ = "pagt_patch"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    diff: Mapped[str] = mapped_column(Text)
    source: Mapped[str] = mapped_column(String(4096))

    def __repr__(self) -> str:
        return f"Patch(id={self.id}, diff={self.diff}, source={self.source})"


class PAGTRepair(Base):
    __tablename__ = "pagt_repair"

    pov_id: Mapped[int] = mapped_column(
        ForeignKey("pagt_pov.id"), primary_key=True)
    patch_id: Mapped[int] = mapped_column(
        ForeignKey("pagt_patch.id"), primary_key=True)

    def __repr__(self) -> str:
        return f"Repair(pov_id={self.pov_id}, patch_id={self.patch_id})"


class SeedGeneration(Base):
    __tablename__ = 'seed_generation'

    id = Column(Integer, primary_key=True)
    cp_name = Column(String(255), nullable=True)
    harness_id = Column(String(255), nullable=True)
    status = Column(Integer, default=0)
    seed_path = Column(String(4096), nullable=True)

    def __repr__(self):
        return f"<SeedGeneration(cp_name={self.cp_name}, harness_id={self.harness_id}, status={self.status}, seed_path={self.seed_path})>"


class TaskLog(Base):
    __tablename__ = 'task_log'
    id = Column(Integer, primary_key=True)
    last_run_time = Column(DateTime, default=datetime.datetime.now)
    # column to count executions
    execution_count = Column(Integer, default=0)

    def __repr__(self):
        return f"<TaskLog(id={self.id}, last_run_time={self.last_run_time}, execution_count={self.execution_count})>"


def get_db_conn_str():
    # Database connection URL
    db_host = os.getenv('MYDB_HOST').replace('tcp://', '')
    db_user = os.getenv('MYSQL_USER', 'user')
    db_pass = os.getenv('MYSQL_PASSWORD', 'password')
    db_name = os.getenv('MYSQL_DATABASE', 'db')
    connection_string = f'mysql+pymysql://{db_user}:{db_pass}@{db_host}/{db_name}?charset=utf8mb4'
    return connection_string


def get_engine():
    """
    Creates a database engine.
    """
    # print("*****Creating engine...*****")
    engine = create_engine(get_db_conn_str(), echo=False, pool_pre_ping=True)
    return engine


def initialize_database(engine, create_db=True):
    """
    Function to initialize the database by creating all tables.
    """

    for _ in range(20):
        try:
            with engine.connect() as connection:
                print("*****Checking if table exists...*****")
                if create_db:
                    print("Base.metadata.create_all(engine)")
                    Base.metadata.create_all(bind=engine)
                else:
                    print("Table already exists.")
                break
        except OperationalError as e:
            if "Can't connect" in str(e):
                print("Can't connect to the database. Retrying in 10 seconds...")
                time.sleep(10)
            else:
                print(f"Error on Creating Table: {e}")
                break

        except Exception as e:
            print(f"Error on Creating Table: {e}")
            break


# Create a session
print("*****Creating session...*****")
# Session = sessionmaker(bind=get_engine())

print("*****Done creating tables.*****")
