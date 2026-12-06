from datetime import datetime, timezone
from typing import List, Tuple

from sqlalchemy.orm import Session

from app.models.tables import Company, CompanyDomain, CompanyVerificationSource

# All 50 Established Reference Companies (Section 4)
# Note: Reference records establish baseline domain/website identity only;
# they never automatically certify a job offer or recruiter as legitimate.
REFERENCE_COMPANIES: List[Tuple[str, str, str, str, str]] = [
    ("TCS", "tcs.com", "https://www.tcs.com", "IT Services & Consulting", "India"),
    ("Infosys", "infosys.com", "https://www.infosys.com", "IT Services & Consulting", "India"),
    ("Wipro", "wipro.com", "https://www.wipro.com", "IT Services & Consulting", "India"),
    ("HCLTech", "hcltech.com", "https://www.hcltech.com", "IT Services & Consulting", "India"),
    ("Tech Mahindra", "techmahindra.com", "https://www.techmahindra.com", "IT Services & Consulting", "India"),
    ("LTIMindtree", "ltimindtree.com", "https://www.ltimindtree.com", "IT Services & Consulting", "India"),
    ("Accenture", "accenture.com", "https://www.accenture.com", "Consulting & Technology", "Ireland / Global"),
    ("IBM", "ibm.com", "https://www.ibm.com", "Enterprise Technology", "United States"),
    ("Microsoft", "microsoft.com", "https://www.microsoft.com", "Software & Cloud", "United States"),
    ("Google", "google.com", "https://www.google.com", "Technology & Cloud", "United States"),
    ("Amazon", "amazon.com", "https://www.amazon.com", "E-Commerce & Cloud", "United States"),
    ("Apple", "apple.com", "https://www.apple.com", "Consumer Hardware & Software", "United States"),
    ("Adobe", "adobe.com", "https://www.adobe.com", "Creative & Cloud Software", "United States"),
    ("Oracle", "oracle.com", "https://www.oracle.com", "Enterprise Software & Cloud", "United States"),
    ("SAP", "sap.com", "https://www.sap.com", "Enterprise Software", "Germany"),
    ("Cisco", "cisco.com", "https://www.cisco.com", "Networking & Security", "United States"),
    ("Intel", "intel.com", "https://www.intel.com", "Semiconductors", "United States"),
    ("NVIDIA", "nvidia.com", "https://www.nvidia.com", "Semiconductors & AI", "United States"),
    ("Qualcomm", "qualcomm.com", "https://www.qualcomm.com", "Semiconductors & Telecom", "United States"),
    ("Dell Technologies", "dell.com", "https://www.dell.com", "IT Infrastructure & Hardware", "United States"),
    ("HP", "hp.com", "https://www.hp.com", "Hardware & Printing", "United States"),
    ("Samsung", "samsung.com", "https://www.samsung.com", "Electronics & Semiconductors", "South Korea"),
    ("Sony", "sony.com", "https://www.sony.com", "Electronics & Entertainment", "Japan"),
    ("Siemens", "siemens.com", "https://www.siemens.com", "Industrial Technology", "Germany"),
    ("Bosch", "bosch.com", "https://www.bosch.com", "Engineering & Mobility", "Germany"),
    ("Honeywell", "honeywell.com", "https://www.honeywell.com", "Industrial & Aerospace", "United States"),
    ("GE", "ge.com", "https://www.ge.com", "Industrial & Energy", "United States"),
    ("Deloitte", "deloitte.com", "https://www.deloitte.com", "Professional Services", "United Kingdom / Global"),
    ("PwC", "pwc.com", "https://www.pwc.com", "Professional Services", "United Kingdom / Global"),
    ("EY", "ey.com", "https://www.ey.com", "Professional Services", "United Kingdom / Global"),
    ("KPMG", "kpmg.com", "https://kpmg.com", "Professional Services", "Netherlands / Global"),
    ("Capgemini", "capgemini.com", "https://www.capgemini.com", "IT Services & Consulting", "France"),
    ("Cognizant", "cognizant.com", "https://www.cognizant.com", "IT Services & Consulting", "United States"),
    ("Genpact", "genpact.com", "https://www.genpact.com", "Professional Services & BPM", "United States / India"),
    ("CGI", "cgi.com", "https://www.cgi.com", "IT & Business Consulting", "Canada"),
    ("DXC Technology", "dxc.com", "https://dxc.com", "IT Services", "United States"),
    ("NTT DATA", "nttdata.com", "https://www.nttdata.com", "IT Services", "Japan"),
    ("Mphasis", "mphasis.com", "https://www.mphasis.com", "IT Services", "India"),
    ("Persistent Systems", "persistent.com", "https://www.persistent.com", "Software & Engineering", "India"),
    ("Zoho", "zoho.com", "https://www.zoho.com", "SaaS & Cloud Software", "India"),
    ("Freshworks", "freshworks.com", "https://www.freshworks.com", "SaaS Software", "United States / India"),
    ("Flipkart", "flipkart.com", "https://www.flipkart.com", "E-Commerce", "India"),
    ("Walmart", "walmart.com", "https://www.walmart.com", "Retail & Technology", "United States"),
    ("Reliance Industries", "ril.com", "https://www.ril.com", "Conglomerate & Telecom", "India"),
    ("Tata Motors", "tatamotors.com", "https://www.tatamotors.com", "Automotive", "India"),
    ("Mahindra", "mahindra.com", "https://www.mahindra.com", "Automotive & Conglomerate", "India"),
    ("Asian Paints", "asianpaints.com", "https://www.asianpaints.com", "Consumer & Coatings", "India"),
    ("Hindustan Unilever", "hul.co.in", "https://www.hul.co.in", "Consumer Goods", "India"),
    ("ICICI Bank", "icicibank.com", "https://www.icicibank.com", "Banking & Financial Services", "India"),
    ("HDFC Bank", "hdfcbank.com", "https://www.hdfcbank.com", "Banking & Financial Services", "India"),
]


def normalize_company_name(name: str) -> str:
    return "".join(ch for ch in name.lower().strip() if ch.isalnum() or ch.isspace()).strip()


def seed_reference_companies(db: Session) -> int:
    """Idempotently seed the 50 established reference companies."""
    existing_names = {c.name.lower() for c in db.query(Company).all()}
    added = 0
    now = datetime.now(timezone.utc)

    for name, domain, website, industry, country in REFERENCE_COMPANIES:
        if name.lower() in existing_names:
            continue

        company = Company(
            name=name,
            normalized_name=normalize_company_name(name),
            official_domain=domain,
            official_website=website,
            industry=industry,
            country=country,
            careers_page=None,  # Only populated if independently verified
            classification="Established reference company",
            is_reference_company=True,
            last_checked_at=now,
        )
        db.add(company)
        db.flush()

        db.add(
            CompanyDomain(
                company_id=company.id,
                domain=domain,
                is_primary=True,
                is_verified=True,
            )
        )
        db.add(
            CompanyVerificationSource(
                company_id=company.id,
                source_name="Official Corporate Website",
                source_url=website,
                source_type="official_website",
                verified_at=now,
            )
        )
        if country.startswith("India"):
            db.add(
                CompanyVerificationSource(
                    company_id=company.id,
                    source_name="MCA Corporate Registry Portal (Manual Lookup)",
                    source_url="https://www.mca.gov.in/mcafoportal/viewCompanyMasterData.do",
                    source_type="mca_portal",
                    verified_at=now,
                )
            )
        added += 1

    if added > 0:
        db.commit()
    return added
