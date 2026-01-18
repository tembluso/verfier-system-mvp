import { useState, useEffect } from 'react'
import { MapContainer, TileLayer, CircleMarker, Popup } from 'react-leaflet'
import { Link } from 'react-router-dom'
import api from '../services/api'
import { Filter, AlertTriangle } from 'lucide-react'
import 'leaflet/dist/leaflet.css'

interface GeoContent {
  id: number
  title: string
  latitude: number
  longitude: number
  vscore: number
  platform: string
  classification: string[]
  location_name: string | null
}

export default function GeoMap() {
  const [geoData, setGeoData] = useState<GeoContent[]>([])
  const [loading, setLoading] = useState(true)
  const [minVscore, setMinVscore] = useState(0)
  const [platform, setPlatform] = useState('all')

  const platforms = ['all', 'twitter', 'facebook', 'instagram', 'telegram', 'youtube']

  useEffect(() => {
    fetchGeoData()
  }, [minVscore, platform])

  const fetchGeoData = async () => {
    setLoading(true)
    try {
      const params = new URLSearchParams()
      if (minVscore > 0) params.set('min_vscore', minVscore.toString())
      if (platform !== 'all') params.set('platform', platform)

      const response = await api.get(`/api/dashboard/geo?${params.toString()}`)
      setGeoData(response.data)
    } catch (error) {
      console.error('Error fetching geo data:', error)
    } finally {
      setLoading(false)
    }
  }

  const getMarkerColor = (vscore: number) => {
    if (vscore >= 80) return '#ef4444'
    if (vscore >= 60) return '#f59e0b'
    if (vscore >= 40) return '#3b82f6'
    return '#10b981'
  }

  const getMarkerRadius = (vscore: number) => {
    return Math.max(8, Math.min(20, vscore / 5))
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-gray-900">Geospatial Heat Map</h1>
      </div>

      {/* Filters */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-4">
        <div className="flex flex-wrap gap-4 items-center">
          <div className="flex items-center gap-2">
            <Filter className="h-5 w-5 text-gray-500" />
            <span className="text-sm font-medium text-gray-700">Filters:</span>
          </div>

          <select
            value={platform}
            onChange={(e) => setPlatform(e.target.value)}
            className="px-3 py-1.5 border border-gray-300 rounded-lg text-sm focus:ring-2 focus:ring-primary-500 focus:border-primary-500"
          >
            {platforms.map((p) => (
              <option key={p} value={p}>
                {p === 'all' ? 'All Platforms' : p.charAt(0).toUpperCase() + p.slice(1)}
              </option>
            ))}
          </select>

          <div className="flex items-center gap-2">
            <label className="text-sm text-gray-700">Min V-Score:</label>
            <input
              type="range"
              min="0"
              max="100"
              value={minVscore}
              onChange={(e) => setMinVscore(parseInt(e.target.value))}
              className="w-32"
            />
            <span className="text-sm font-medium text-gray-900 w-8">{minVscore}</span>
          </div>

          {/* Legend */}
          <div className="flex items-center gap-4 ml-auto">
            <span className="text-sm text-gray-500">V-Score:</span>
            <div className="flex items-center gap-1">
              <div className="w-3 h-3 rounded-full bg-green-500"></div>
              <span className="text-xs text-gray-600">0-40</span>
            </div>
            <div className="flex items-center gap-1">
              <div className="w-3 h-3 rounded-full bg-blue-500"></div>
              <span className="text-xs text-gray-600">40-60</span>
            </div>
            <div className="flex items-center gap-1">
              <div className="w-3 h-3 rounded-full bg-yellow-500"></div>
              <span className="text-xs text-gray-600">60-80</span>
            </div>
            <div className="flex items-center gap-1">
              <div className="w-3 h-3 rounded-full bg-red-500"></div>
              <span className="text-xs text-gray-600">80+</span>
            </div>
          </div>
        </div>
      </div>

      {/* Map */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-200 overflow-hidden">
        {loading ? (
          <div className="flex items-center justify-center h-[600px]">
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
          </div>
        ) : (
          <div className="h-[600px]">
            <MapContainer
              center={[40.4168, -3.7038]}
              zoom={3}
              style={{ height: '100%', width: '100%' }}
            >
              <TileLayer
                attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
                url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
              />
              {geoData.map((item) => (
                <CircleMarker
                  key={item.id}
                  center={[item.latitude, item.longitude]}
                  radius={getMarkerRadius(item.vscore)}
                  fillColor={getMarkerColor(item.vscore)}
                  color={getMarkerColor(item.vscore)}
                  weight={2}
                  opacity={0.8}
                  fillOpacity={0.5}
                >
                  <Popup>
                    <div className="p-2 min-w-[200px]">
                      <h3 className="font-semibold text-gray-900 mb-2">{item.title}</h3>
                      <div className="space-y-1 text-sm">
                        <p className="flex items-center gap-2">
                          <AlertTriangle className="h-4 w-4 text-gray-500" />
                          <span className="font-medium">V-Score:</span> {item.vscore.toFixed(1)}
                        </p>
                        <p>
                          <span className="font-medium">Platform:</span> {item.platform}
                        </p>
                        {item.location_name && (
                          <p>
                            <span className="font-medium">Location:</span> {item.location_name}
                          </p>
                        )}
                        <div className="flex flex-wrap gap-1 mt-2">
                          {item.classification.map((cat) => (
                            <span
                              key={cat}
                              className="px-2 py-0.5 bg-gray-100 text-gray-600 rounded text-xs"
                            >
                              {cat}
                            </span>
                          ))}
                        </div>
                        <Link
                          to={`/content/${item.id}`}
                          className="block mt-2 text-primary-600 hover:text-primary-700 text-sm font-medium"
                        >
                          View Details →
                        </Link>
                      </div>
                    </div>
                  </Popup>
                </CircleMarker>
              ))}
            </MapContainer>
          </div>
        )}
      </div>

      {/* Stats */}
      <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-4">
        <p className="text-sm text-gray-600">
          Showing <span className="font-semibold">{geoData.length}</span> geotagged content items
          {minVscore > 0 && (
            <span> with V-Score ≥ {minVscore}</span>
          )}
          {platform !== 'all' && (
            <span> from {platform}</span>
          )}
        </p>
      </div>
    </div>
  )
}
