
import "./PricingSelect.css";

export default function PricingSelect({
  pricing,
  selectedPricing,
  onChange,
}) {
  return (
    <div className="pricing-select">
      <label htmlFor="pricing">Tipo de precio:</label>

      <select
        id="pricing"
        value={selectedPricing}
        onChange={(event) => onChange(event.target.value)}
      >
        {pricing.map((option) => (
          <option key={option.code} value={option.code}>
            {option.description}
          </option>
        ))}
      </select>
    </div>
  );
}
