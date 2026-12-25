import { useData } from '../data.jsx'
import MapView from '../MapView.jsx'
import { videoLink } from '../route.js'
import { Card, Page } from '../ui.jsx'

export default function CameraMap() {
  const { map, reload, setError } = useData()
  return <Page title="Camera map" lead="Where each species was recorded, and at which camera it was seen next."><Card>
    <MapView data={map} onChange={reload} onError={setError} onOpen={(id) => { location.hash = videoLink(id) }} /></Card></Page>
}
