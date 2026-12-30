"""The numbers for the story of the Lofoten Basin Eddy, from Copernicus Marine (free, with a login). Run it in the repository asif-hycom, where the login is (branch cmems-t2, workflow "Copernicus test", as tools/c.py); then lofoten_maps.py makes the maps.
Satellites: the height of the sea, a map a day of 1/8 degree (SEALEVEL_GLO_PHY_L4_MY_008_047 since 1993, NRT_008_046 for the last year). adt is the height itself; the monthly files have only sla, the difference from the mean, and adt - sla is the same on every day.
Model: the European analysis of the ocean, 1/12 degree (GLOBAL_ANALYSISFORECAST_PHY_001_024): temperature and currents at all depths, for the picture from the side."""
import copernicusmarine as cm, numpy as np, pandas as pd, time
T0 = time.time(); B = dict(latitude=slice(62.5, 75.5), longitude=slice(-14, 22)); M, N = "cmems_obs-sl_glo_phy-ssh_my_allsat-l4-duacs-0.125deg_P1", "cmems_obs-sl_glo_phy-ssh_nrt_allsat-l4-duacs-0.125deg_P1D"


def pack(name, d, v, scale):
    d = d.sel(**B)[v].load(); a = {k: np.where(np.isfinite(d[k].values), np.round(d[k].values * scale), -32768).astype(np.int16) for k in v}
    np.savez_compressed(f"out/{name}.npz", t=np.atleast_1d(d.time.values).astype("datetime64[h]").astype(str), la=d.latitude.values, lo=d.longitude.values, **a); print("saved", name, a[v[0]].shape, round(time.time() - T0), "s", flush=True)


pack("months", cm.open_dataset(dataset_id=M + "M-m"), ["sla"], 10000)
d = cm.open_dataset(dataset_id=M + "D", service="arco-geo-series"); pack("mean", d.sel(time=slice("2010-07-01", "2010-07-02")), ["adt", "sla"], 10000); pack("spring2023", d.sel(time=slice("2023-03-10", "2023-05-10")), ["adt", "ugos", "vgos"], 1000)
n = cm.open_dataset(dataset_id=N, service="arco-geo-series"); end = pd.Timestamp(n.time.values[-1]); pack("year", n.sel(time=slice(end - pd.Timedelta(days=370), end)), ["adt", "ugos", "vgos"], 1000)
for q, vs in (("thetao", ["thetao"]), ("cur", ["uo", "vo"])):
    g = cm.open_dataset(dataset_id=f"cmems_mod_glo_phy-{q}_anfc_0.083deg_P1D-m", service="arco-geo-series")
    z = g[vs].sel(time="2026-12-20", method="nearest").sel(latitude=slice(68.4, 71.2), longitude=slice(-3, 9)).load(); np.savez_compressed(f"out/glo_{q}_2026-12-20.npz", la=z.latitude.values, lo=z.longitude.values, de=z.depth.values, **{k: z[k].values.astype(np.float32) for k in vs})
