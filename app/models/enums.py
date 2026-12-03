import enum


class Gender(str, enum.Enum):
    MALE = "MALE"
    FEMALE = "FEMALE"


class Role(str, enum.Enum):
    ADMIN = "ADMIN"
    DOCTOR = "DOCTOR"
    STAFF = "STAFF"


class Department(str, enum.Enum):
    RADIOLOGY = "RADIOLOGY"                  # 영상의학과
    PULMONOLOGY = "PULMONOLOGY"              # 호흡기내과
    INTERNAL_MEDICINE = "INTERNAL_MEDICINE"  # 내과
    EMERGENCY = "EMERGENCY"                  # 응급의학과