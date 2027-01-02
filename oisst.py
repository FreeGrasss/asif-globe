"""The sea temperature of NOAA (OISST v2.1), a file a day. First NOAA's own copy at Amazon, which is meant for programs; that one is often a week or two behind, so the newest days come from NCEI's data service (THREDDS),
which is for programs too. Never from www.ncei.noaa.gov/data: the robots.txt there asks robots to stay out of it (found on 2 January 2027; until then we read there). The files are the same in all three places."""
OPEN, SERVE = "https://noaa-cdr-sea-surface-temp-optimum-interpolation-pds.s3.amazonaws.com/data/v2.1/avhrr", "https://www.ncei.noaa.gov/thredds/fileServer/OisstBase/NetCDF/V2.1/AVHRR"


def oisst(get, t, early=False):
    """the file of day t as bytes; early: the first, preliminary version. get: a function that fetches an address (with tries=), or falls over when it isn't there"""
    n = f"{t:%Y%m}/oisst-avhrr-v02r01.{t:%Y%m%d}{'_preliminary' * bool(early)}.nc"
    try: return get(f"{OPEN}/{n}", tries=1)
    except Exception: return get(f"{SERVE}/{n}", tries=2)
