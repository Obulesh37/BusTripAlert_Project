import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { bookingApi, extractApiErrorMessage, geographyApi } from '../api/client';
import LocationSearch from '../components/LocationSearch';
import { useAuth } from '../context/AuthContext';

function PaginationControls({ pagination, onChange }) {
  if (!pagination || pagination.total_pages <= 1) return null;
  return (
    <div className="d-flex justify-content-between align-items-center mt-2">
      <button
        type="button"
        className="btn btn-sm btn-outline-secondary"
        disabled={pagination.page <= 1}
        onClick={() => onChange(pagination.page - 1)}
      >
        Previous
      </button>
      <span className="small text-muted">
        Page {pagination.page} of {pagination.total_pages} ({pagination.count} records)
      </span>
      <button
        type="button"
        className="btn btn-sm btn-outline-secondary"
        disabled={pagination.page >= pagination.total_pages}
        onClick={() => onChange(pagination.page + 1)}
      >
        Next
      </button>
    </div>
  );
}

function LocationMapPreview({ location }) {
  const latitude = Number(location.latitude);
  const longitude = Number(location.longitude);
  if (!location.is_verified || !location.gps_provenance || !Number.isFinite(latitude) || !Number.isFinite(longitude)) {
    return <p className="small text-warning mb-0">No independently verified GPS location is available.</p>;
  }
  const delta = 0.015;
  const bbox = [
    longitude - delta,
    latitude - delta,
    longitude + delta,
    latitude + delta,
  ].join('%2C');
  const mapUrl = `https://www.openstreetmap.org/export/embed.html?bbox=${bbox}&layer=mapnik&marker=${latitude}%2C${longitude}`;
  return (
    <div>
      <iframe
        title={`Map preview for ${location.name}`}
        src={mapUrl}
        className="w-100 border rounded mt-2"
        height="240"
        loading="lazy"
      />
      <a href={`https://www.openstreetmap.org/?mlat=${latitude}&mlon=${longitude}#map=16/${latitude}/${longitude}`} target="_blank" rel="noreferrer">
        Open map source
      </a>
      <div className="small text-muted">
        GPS source: {location.gps_source_name} · {location.gps_provenance}
      </div>
    </div>
  );
}

export default function GeographyPage() {
  const { isAuthenticated } = useAuth();
  const [source, setSource] = useState(null);
  const [destination, setDestination] = useState(null);
  const [countries, setCountries] = useState([]);
  const [states, setStates] = useState([]);
  const [cities, setCities] = useState([]);
  const [stops, setStops] = useState([]);
  const [districts, setDistricts] = useState([]);
  const [localities, setLocalities] = useState([]);
  const [hierarchyLoading, setHierarchyLoading] = useState(false);
  const [initialLoading, setInitialLoading] = useState(true);
  const [pageInfo, setPageInfo] = useState({});
  const [hierarchySelection, setHierarchySelection] = useState({
    country: '',
    state: '',
    district: '',
    city: '',
    locality: '',
  });
  const [demoData, setDemoData] = useState(null);
  const [error, setError] = useState('');
  const [pickupStopId, setPickupStopId] = useState('');
  const [destinationStopId, setDestinationStopId] = useState('');
  const [journeyRequests, setJourneyRequests] = useState([]);
  const [journeyLoading, setJourneyLoading] = useState(false);
  const [journeyError, setJourneyError] = useState('');
  const [journeyMessage, setJourneyMessage] = useState('');

  useEffect(() => {
    Promise.all([
      geographyApi.countries(),
      geographyApi.states(),
      geographyApi.cities(),
      geographyApi.pickupPoints(),
      geographyApi.demo(),
    ])
      .then(([countriesResponse, statesResponse, citiesResponse, stopsResponse, demoResponse]) => {
        setCountries(countriesResponse.data?.data?.countries || []);
        setStates(statesResponse.data?.data?.states || []);
        setCities(citiesResponse.data?.data?.cities || []);
        setStops(stopsResponse.data?.data?.pickup_points || []);
        setPageInfo({
          countries: countriesResponse.data?.data?.pagination,
          states: statesResponse.data?.data?.pagination,
          cities: citiesResponse.data?.data?.pagination,
        });
        setDemoData(demoResponse.data?.data || null);
        const csvStops = demoResponse.data?.data?.csv_stops || [];
        setPickupStopId((current) => current || String(
          csvStops.find((stop) => stop.name === 'Pandit Nehru Bus Station')?.id || '',
        ));
        setDestinationStopId((current) => current || String(
          csvStops.find((stop) => stop.name === 'MGBS Hyderabad')?.id || '',
        ));
      })
      .catch((err) => setError(extractApiErrorMessage(err, 'Could not load the geography database.')))
      .finally(() => setInitialLoading(false));
  }, []);

  useEffect(() => {
    if (!isAuthenticated) {
      setJourneyRequests([]);
      return;
    }
    bookingApi.listJourneyRequests()
      .then((response) => {
        setJourneyRequests(response.data?.data?.journey_requests || []);
      })
      .catch((err) => {
        setJourneyError(extractApiErrorMessage(err, 'Could not load saved journey requests.'));
      });
  }, [isAuthenticated]);

  const loadCountries = async (page = 1) => {
    setHierarchyLoading(true);
    try {
      const response = await geographyApi.countries('', page);
      const values = response.data?.data?.countries || [];
      setCountries((current) => page === 1 ? values : [...current, ...values]);
      setPageInfo((current) => ({ ...current, countries: response.data?.data?.pagination }));
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Could not load countries.'));
    } finally {
      setHierarchyLoading(false);
    }
  };

  const loadDistricts = async (stateId, page = 1) => {
    if (page === 1) {
      setHierarchySelection((current) => ({
        ...current,
        state: stateId,
        district: '',
        city: '',
        locality: '',
      }));
      setDistricts([]);
      setCities([]);
      setLocalities([]);
      setStops([]);
    }
    if (!stateId) return;
    setHierarchyLoading(true);
    try {
      const response = await geographyApi.districts('', stateId, page);
      const values = response.data?.data?.districts || [];
      setDistricts((current) => page === 1 ? values : [...current, ...values]);
      setPageInfo((current) => ({ ...current, districts: response.data?.data?.pagination }));
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Could not load districts.'));
    } finally {
      setHierarchyLoading(false);
    }
  };

  const loadStates = async (countryId, page = 1) => {
    if (page === 1) {
      setHierarchySelection({
        country: countryId,
        state: '',
        district: '',
        city: '',
        locality: '',
      });
      setStates([]);
      setDistricts([]);
      setCities([]);
      setLocalities([]);
      setStops([]);
    }
    if (!countryId) return;
    setHierarchyLoading(true);
    try {
      const response = await geographyApi.states('', countryId, page);
      const values = response.data?.data?.states || [];
      setStates((current) => page === 1 ? values : [...current, ...values]);
      setPageInfo((current) => ({ ...current, states: response.data?.data?.pagination }));
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Could not load states.'));
    } finally {
      setHierarchyLoading(false);
    }
  };

  const loadCities = async (districtId, page = 1) => {
    if (page === 1) {
      setHierarchySelection((current) => ({
        ...current,
        district: districtId,
        city: '',
        locality: '',
      }));
      setCities([]);
      setLocalities([]);
      setStops([]);
    }
    if (!districtId) return;
    setHierarchyLoading(true);
    try {
      const response = await geographyApi.cities('', districtId, page);
      const values = response.data?.data?.cities || [];
      setCities((current) => page === 1 ? values : [...current, ...values]);
      setPageInfo((current) => ({ ...current, cities: response.data?.data?.pagination }));
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Could not load cities.'));
    } finally {
      setHierarchyLoading(false);
    }
  };

  const loadLocalities = async (cityId, page = 1) => {
    if (page === 1) {
      setHierarchySelection((current) => ({
        ...current,
        city: cityId,
        locality: '',
      }));
      setLocalities([]);
      setStops([]);
    }
    if (!cityId) return;
    setHierarchyLoading(true);
    try {
      const localityResponse = await geographyApi.locations('', cityId, page);
      const values = localityResponse.data?.data?.locations || [];
      setLocalities((current) => page === 1 ? values : [...current, ...values]);
      setPageInfo((current) => ({ ...current, localities: localityResponse.data?.data?.pagination }));
      if (page === 1) await loadStops(cityId, 1);
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Could not load localities and bus stops.'));
    } finally {
      setHierarchyLoading(false);
    }
  };

  const loadStops = async (cityId, page = 1, localityId = '') => {
    if (!cityId) return;
    try {
      const response = await geographyApi.stops('', cityId, page, localityId);
      const values = response.data?.data?.stops || [];
      setStops((current) => page === 1 ? values : [...current, ...values]);
      setPageInfo((current) => ({ ...current, stops: response.data?.data?.pagination }));
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Could not load bus stops.'));
    }
  };

  const loadLocalityStops = async (localityId) => {
    setHierarchySelection((current) => ({ ...current, locality: localityId }));
    if (!localityId) {
      await loadStops(hierarchySelection.city, 1);
      return;
    }
    setHierarchyLoading(true);
    try {
      await loadStops(hierarchySelection.city, 1, localityId);
    } catch (err) {
      setError(extractApiErrorMessage(err, 'Could not load bus stops.'));
    } finally {
      setHierarchyLoading(false);
    }
  };

  const saveJourneyRequest = async (event) => {
    event.preventDefault();
    setJourneyError('');
    setJourneyMessage('');
    if (!pickupStopId || !destinationStopId) {
      setJourneyError('Select both a pickup and destination stop.');
      return;
    }
    setJourneyLoading(true);
    try {
      const response = await bookingApi.createJourneyRequest({
        pickup_stop: Number(pickupStopId),
        destination_stop: Number(destinationStopId),
      });
      setJourneyMessage(response.data?.message || 'Journey selection saved.');
      const listResponse = await bookingApi.listJourneyRequests();
      setJourneyRequests(listResponse.data?.data?.journey_requests || []);
    } catch (err) {
      setJourneyError(extractApiErrorMessage(err, 'Could not save this journey selection.'));
    } finally {
      setJourneyLoading(false);
    }
  };

  const csvStops = demoData?.csv_stops || [];
  const selectedPickup = csvStops.find((stop) => String(stop.id) === pickupStopId);
  const selectedDestination = csvStops.find((stop) => String(stop.id) === destinationStopId);
  const candidateDetails = (stop) => stop && (
    <div className="small text-muted mt-1">
      {stop.code} · {stop.locality_name || 'No locality'} · {stop.source_type} · {stop.verification_status}
      {' · GPS: '}
      {stop.latitude != null && stop.longitude != null
        ? `${stop.latitude}, ${stop.longitude}`
        : 'unavailable'}
    </div>
  );

  return (
    <div className="container py-4">
      <div className="bta-hero-banner mb-4">
        <span className="badge bg-warning text-dark mb-2">Shared Geography</span>
        <h1 className="h3 fw-bold mb-1">Location, Pickup & Map Preview</h1>
        <p className="mb-0 text-white-50">Database-backed locations shared by every dashboard.</p>
      </div>
      {error && <div className="alert alert-danger">{error}</div>}
      {!initialLoading && countries.length === 0 && (
        <div className="alert alert-warning">
          No administrator-verified geography is available yet. Imported candidates remain hidden here until an administrator verifies them.
        </div>
      )}

      <section className="bta-card p-4 mb-4" aria-labelledby="hierarchy-heading">
        <h2 className="h5 fw-bold mb-3" id="hierarchy-heading">Verified Geography Hierarchy</h2>
        {initialLoading && <div className="small text-muted mb-2">Loading verified geography...</div>}
        {hierarchyLoading && <div className="small text-muted mb-2">Loading geography selections...</div>}
        <div className="row g-3">
          <div className="col-md-6 col-lg-2">
            <label className="form-label" htmlFor="geo-country">Country</label>
            <select id="geo-country" className="form-select" value={hierarchySelection.country} onChange={(event) => loadStates(event.target.value)}>
              <option value="">Select country</option>
              {countries.map((item) => <option value={item.id} key={item.id}>{item.name}</option>)}
            </select>
            <PaginationControls pagination={pageInfo.countries} onChange={loadCountries} />
          </div>
          <div className="col-md-6 col-lg-2">
            <label className="form-label" htmlFor="geo-state">State</label>
            <select id="geo-state" className="form-select" value={hierarchySelection.state} onChange={(event) => loadDistricts(event.target.value)} disabled={!hierarchySelection.country}>
              <option value="">Select state</option>
              {states.map((item) => <option value={item.id} key={item.id}>{item.name}</option>)}
            </select>
            <PaginationControls
              pagination={hierarchySelection.country ? pageInfo.states : null}
              onChange={(page) => loadStates(hierarchySelection.country, page)}
            />
          </div>
          <div className="col-md-6 col-lg-2">
            <label className="form-label" htmlFor="geo-district">District</label>
            <select id="geo-district" className="form-select" value={hierarchySelection.district} onChange={(event) => loadCities(event.target.value)} disabled={!hierarchySelection.state}>
              <option value="">Select district</option>
              {districts.map((item) => <option value={item.id} key={item.id}>{item.name}</option>)}
            </select>
            <PaginationControls
              pagination={hierarchySelection.state ? pageInfo.districts : null}
              onChange={(page) => loadDistricts(hierarchySelection.state, page)}
            />
          </div>
          <div className="col-md-6 col-lg-2">
            <label className="form-label" htmlFor="geo-city">City / Town / Village</label>
            <select id="geo-city" className="form-select" value={hierarchySelection.city} onChange={(event) => loadLocalities(event.target.value)} disabled={!hierarchySelection.district}>
              <option value="">Select city</option>
              {cities.map((item) => <option value={item.id} key={item.id}>{item.name}</option>)}
            </select>
            <PaginationControls
              pagination={hierarchySelection.district ? pageInfo.cities : null}
              onChange={(page) => loadCities(hierarchySelection.district, page)}
            />
          </div>
          <div className="col-md-6 col-lg-3">
            <label className="form-label" htmlFor="geo-locality">Locality</label>
            <select id="geo-locality" className="form-select" value={hierarchySelection.locality} onChange={(event) => loadLocalityStops(event.target.value)} disabled={!hierarchySelection.city}>
              <option value="">Select locality</option>
              {localities.map((item) => <option value={item.id} key={item.id}>{item.name}</option>)}
            </select>
            <PaginationControls
              pagination={hierarchySelection.city ? pageInfo.localities : null}
              onChange={(page) => loadLocalities(hierarchySelection.city, page)}
            />
          </div>
          <div className="col-md-12 col-lg-3">
            <label className="form-label" htmlFor="geo-stop">Verified bus stop</label>
            <select id="geo-stop" className="form-select" disabled={stops.length === 0} onChange={(event) => {
              const stop = stops.find((item) => String(item.id) === event.target.value);
              setDestination(stop || null);
            }}>
              <option value="">Select bus stop</option>
              {stops.map((item) => <option value={item.id} key={item.id}>{item.name}</option>)}
            </select>
            <PaginationControls
              pagination={hierarchySelection.city ? pageInfo.stops : null}
              onChange={(page) => loadStops(hierarchySelection.city, page, hierarchySelection.locality)}
            />
          </div>
        </div>
        {stops.length === 0 && hierarchySelection.locality && (
          <div className="small text-warning mt-3">No verified bus stops are available for this locality.</div>
        )}
      </section>

      <section className="bta-card p-4 mb-4" aria-labelledby="csv-journey-heading">
        <div className="mb-3">
          <span className="badge text-bg-warning mb-2">CSV DATA · UNVERIFIED</span>
          <h2 className="h5 fw-bold mb-1" id="csv-journey-heading">Select Pickup and Destination</h2>
          <p className="small text-muted mb-0">
            These imported CSV stops are candidates only. Saving creates a journey request in SQLite,
            not a booking; unverified stops cannot be used for passenger travel.
          </p>
        </div>
        <form className="row g-3" onSubmit={saveJourneyRequest}>
          <div className="col-md-5">
            <label className="form-label" htmlFor="csv-pickup-stop">Pickup stop</label>
            <select
              id="csv-pickup-stop"
              className="form-select"
              value={pickupStopId}
              onChange={(event) => setPickupStopId(event.target.value)}
              required
            >
              <option value="">Select a pickup stop</option>
              {csvStops.map((stop) => (
                <option value={stop.id} key={`pickup-${stop.id}`}>
                  {stop.name} ({stop.code}) — {stop.city_name}, {stop.state_name}
                </option>
              ))}
            </select>
            {candidateDetails(selectedPickup)}
          </div>
          <div className="col-md-5">
            <label className="form-label" htmlFor="csv-destination-stop">Destination stop</label>
            <select
              id="csv-destination-stop"
              className="form-select"
              value={destinationStopId}
              onChange={(event) => setDestinationStopId(event.target.value)}
              required
            >
              <option value="">Select a destination stop</option>
              {csvStops.map((stop) => (
                <option value={stop.id} key={`destination-${stop.id}`}>
                  {stop.name} ({stop.code}) — {stop.city_name}, {stop.state_name}
                </option>
              ))}
            </select>
            {candidateDetails(selectedDestination)}
          </div>
          <div className="col-md-2 d-flex align-items-end">
            <button
              className="btn btn-bta-primary w-100"
              type="submit"
              disabled={journeyLoading || !isAuthenticated || !demoData?.csv_stops?.length}
            >
              {journeyLoading ? 'Saving…' : 'Save selection'}
            </button>
          </div>
        </form>
        {!isAuthenticated && (
          <div className="small text-muted mt-2">
            <Link to="/login">Sign in</Link> to save this selection to your account.
          </div>
        )}
        {(!demoData?.csv_stops || demoData.csv_stops.length === 0) && (
          <div className="small text-warning mt-2">
            No CSV stops loaded. In the backend folder, run <code>python manage.py import_geography_csv_demo</code>.
          </div>
        )}
        {journeyError && <div className="alert alert-danger mt-3 mb-0">{journeyError}</div>}
        {journeyMessage && <div className="alert alert-success mt-3 mb-0">{journeyMessage}</div>}
        {journeyRequests.length > 0 && (
          <div className="mt-4">
            <h3 className="h6 fw-bold">Your saved journey requests</h3>
            {journeyRequests.map((item) => (
              <div className="border rounded p-2 mb-2" key={item.id}>
                <strong>{item.pickup_name}</strong> ({item.pickup_city}) to{' '}
                <strong>{item.destination_name}</strong> ({item.destination_city})
                {item.is_demo && <span className="badge text-bg-warning ms-2">Unverified demo · not a booking</span>}
              </div>
            ))}
          </div>
        )}
      </section>

      <div className="row g-4 mb-4">
        <div className="col-md-6">
          <LocationSearch label="Source location" onChange={setSource} onQueryChange={() => setSource(null)} />
        </div>
        <div className="col-md-6">
          <LocationSearch
            label="Destination location"
            onChange={setDestination}
            onQueryChange={() => setDestination(null)}
            onlyPickupPoints
          />
        </div>
      </div>

      {(source || destination) && (
        <div className="bta-card p-4 mb-4">
          <h2 className="h5 fw-bold">Selected locations</h2>
          <div className="row g-3">
            <div className="col-md-6">
              <strong>Source:</strong> {source?.name || 'Not selected'}
              {source?.latitude != null && <div>GPS: {source.latitude}, {source.longitude}</div>}
              {source && <LocationMapPreview location={source} />}
            </div>
            <div className="col-md-6">
              <strong>Destination:</strong> {destination?.name || 'Not selected'}
              {destination?.latitude != null && <div>GPS: {destination.latitude}, {destination.longitude}</div>}
              {destination && <LocationMapPreview location={destination} />}
            </div>
          </div>


        </div>
      )}

      <div className="row g-4">
        <div className="col-md-4">
          <div className="bta-card p-4">
            <h2 className="h5 fw-bold">States ({states.length})</h2>
            {states.map((item) => <div className="border-bottom py-1" key={item.id}>{item.name} ({item.code})</div>)}
            {states.length === 0 && <p className="small text-muted mb-0">No verified states loaded.</p>}
          </div>
        </div>
        <div className="col-md-4">
          <div className="bta-card p-4">
            <h2 className="h5 fw-bold">Cities ({cities.length})</h2>
            {cities.slice(0, 30).map((item) => <div className="border-bottom py-1" key={item.id}>{item.name}</div>)}
            {cities.length === 0 && <p className="small text-muted mb-0">No verified cities loaded.</p>}
          </div>
        </div>
        <div className="col-md-4">
          <div className="bta-card p-4">
            <h2 className="h5 fw-bold">Approved Pickup Points ({stops.length})</h2>
            {stops.slice(0, 30).map((item) => <div className="border-bottom py-1" key={item.id}>{item.name}</div>)}
            {stops.length === 0 && <p className="small text-muted mb-0">No verified, approved pickup points loaded.</p>}
          </div>
        </div>
      </div>

    </div>
  );
}
