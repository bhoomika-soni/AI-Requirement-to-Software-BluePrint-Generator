import { useId, useState } from 'react';

interface FormFieldProps {
  label: string;
  type: 'text' | 'email' | 'password';
  value: string;
  onChange: (value: string) => void;
  autoComplete: string;
  error?: string;
  maxLength?: number;
}

export function FormField({ label, type, value, onChange, autoComplete, error, maxLength }: FormFieldProps) {
  const id = useId();
  const [visible, setVisible] = useState(false);
  const isPassword = type === 'password';

  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      <div className={`field__control${error ? ' field__control--error' : ''}`}>
        <input
          id={id}
          type={isPassword && visible ? 'text' : type}
          value={value}
          onChange={(event) => onChange(event.target.value)}
          autoComplete={autoComplete}
          maxLength={maxLength}
          aria-invalid={Boolean(error)}
          aria-describedby={error ? `${id}-error` : undefined}
        />
        {isPassword ? (
          <button
            type="button"
            className="field__toggle"
            onClick={() => setVisible((current) => !current)}
            aria-label={`${visible ? 'Hide' : 'Show'} ${label.toLowerCase()}`}
          >
            {visible ? 'Hide' : 'Show'}
          </button>
        ) : null}
      </div>
      {error ? (
        <p className="field__error" id={`${id}-error`}>
          {error}
        </p>
      ) : null}
    </div>
  );
}
