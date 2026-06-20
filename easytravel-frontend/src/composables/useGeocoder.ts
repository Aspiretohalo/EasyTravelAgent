const AMAP_KEY = import.meta.env.VITE_AMAP_KEY || ''

function loadAMapScript(): Promise<void> {
  return new Promise((resolve, reject) => {
    if (!AMAP_KEY) { reject(new Error('No AMap key')); return }
    if ((window as any).AMap) { resolve(); return }
    const script = document.createElement('script')
    script.src = `https://webapi.amap.com/maps?v=2.0&key=${AMAP_KEY}&plugin=AMap.Geocoder`
    script.onload = () => resolve()
    script.onerror = () => reject(new Error('AMap load failed'))
    document.head.appendChild(script)
  })
}

export function useGeocoder() {
  async function batchGeocode(names: string[]): Promise<Map<string, { lng: number; lat: number }>> {
    const result = new Map<string, { lng: number; lat: number }>()
    if (!AMAP_KEY || names.length === 0) return result

    try {
      await loadAMapScript()
      const AMap = (window as any).AMap

      await new Promise<void>((resolve) => {
        const done = () => resolve()
        const timeout = setTimeout(done, 8000) // 8s fallback
        try {
          AMap.plugin('AMap.Geocoder', () => {
            const geocoder = new AMap.Geocoder({})

            const promises = names.map(name =>
              new Promise<void>(resolveOne => {
                geocoder.getLocation(name, (status: string, geocodeResult: any) => {
                  if (status === 'complete' && geocodeResult.info === 'OK') {
                    const loc = geocodeResult.geocodes[0]?.location
                    if (loc) {
                      result.set(name, { lng: loc.lng, lat: loc.lat })
                    }
                  }
                  resolveOne()
                })
              })
            )

            Promise.all(promises).then(() => { clearTimeout(timeout); done() })
          })
        } catch {
          clearTimeout(timeout)
          done()
        }
      })
    } catch (e) {
      console.warn('Geocoding failed:', e)
    }

    return result
  }

  return { batchGeocode }
}
