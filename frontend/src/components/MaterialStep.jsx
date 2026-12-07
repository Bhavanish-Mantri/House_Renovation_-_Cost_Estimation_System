export default function MaterialStep({ regions, materials, onRegionsChange, onNext }) {
  function assignMaterial(regionId, materialId) {
    const mat = materials.find((m) => m.material_id === materialId);
    onRegionsChange(
      regions.map((r) =>
        r.region_id === regionId
          ? {
              ...r,
              material_id: materialId,
              color: r.color || mat?.default_color || "#D8C7A6",
              texture: mat?.default_texture || "smooth",
            }
          : r
      )
    );
  }

  function updateRegionStyle(regionId, patch) {
    onRegionsChange(regions.map((r) => (r.region_id === regionId ? { ...r, ...patch } : r)));
  }

  const allAssigned = regions.length > 0 && regions.every((r) => Boolean(r.material_id));

  return (
    <div className="card">
      <h3>Assign Materials & Finishes</h3>
      <p className="muted">
        Select a material, color tint, and texture for each marked region. Displayed rates are editable sample rates for
        planning only.
      </p>

      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Region</th>
              <th>Category</th>
              <th>Material</th>
              <th>Sample Rate</th>
              <th>Color Tint</th>
              <th>Texture</th>
            </tr>
          </thead>
          <tbody>
            {regions.map((reg) => {
              const mat = materials.find((m) => m.material_id === reg.material_id);
              return (
                <tr key={reg.region_id}>
                  <td style={{ fontWeight: 600 }}>{reg.name}</td>
                  <td>{reg.category}</td>
                  <td>
                    <select
                      value={reg.material_id || ""}
                      onChange={(e) => assignMaterial(reg.region_id, e.target.value)}
                    >
                      <option value="">-- Select Material --</option>
                      {materials.map((m) => (
                        <option key={m.material_id} value={m.material_id}>
                          {m.name} ({m.unit})
                        </option>
                      ))}
                    </select>
                  </td>
                  <td className="muted">
                    {mat ? `₹${mat.rate}/${mat.unit} + ₹${mat.labour_rate}/${mat.labour_unit} labour` : "—"}
                  </td>
                  <td>
                    <input
                      type="color"
                      value={reg.color || mat?.default_color || "#D8C7A6"}
                      onChange={(e) => updateRegionStyle(reg.region_id, { color: e.target.value })}
                      disabled={!reg.material_id}
                    />
                  </td>
                  <td>
                    <select
                      value={reg.texture || mat?.default_texture || "smooth"}
                      onChange={(e) => updateRegionStyle(reg.region_id, { texture: e.target.value })}
                      disabled={!reg.material_id}
                    >
                      <option value="smooth">Smooth</option>
                      <option value="textured">Textured</option>
                      <option value="stone">Stone</option>
                      <option value="tile">Tile</option>
                      <option value="wood">Wood</option>
                      <option value="metal">Metal</option>
                      <option value="glass">Glass</option>
                    </select>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      <div style={{ marginTop: "1rem", display: "flex", justifyContent: "flex-end" }}>
        <button className="btn btn-primary" onClick={onNext} disabled={!allAssigned}>
          Generate Preview →
        </button>
      </div>
    </div>
  );
}
