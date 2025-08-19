from sqlalchemy import Boolean, Column, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column


class Base(DeclarativeBase):
    pass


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

    pov_id: Mapped[int] = mapped_column(ForeignKey("pagt_pov.id"), primary_key=True)
    patch_id: Mapped[int] = mapped_column(ForeignKey("pagt_patch.id"), primary_key=True)

    def __repr__(self) -> str:
        return f"Repair(pov_id={self.pov_id}, patch_id={self.patch_id})"


class VDS(Base):
    __tablename__ = "VDS"

    id = Column(Integer, primary_key=True)
    cp_name = Column(String(255))
    filename = Column(String(4096))
    harness_id = Column(String(255))
    harness_name = Column(String(4096))
    commit_id = Column(String(255))
    sanitizer_name = Column(String(255))
    sanitizer_id = Column(String(255))
    sanitizer_text = Column(String(255))
    vds_uuid = Column(String(255))
    reported = Column(Boolean, default=False)
    PoVReproducible = Column(Boolean, default=False)
    PoVVerified = Column(Boolean, default=False)
    status = Column(Integer)
    vds_response = Column(Text)
