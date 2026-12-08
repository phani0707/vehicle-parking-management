import React from 'react';
import { recordFrontendError } from '../../observability/tracing';

export class ErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { hasError: false, message: '' };
  }

  static getDerivedStateFromError(error) {
    return {
      hasError: true,
      message: error?.message || 'Unexpected rendering error.',
    };
  }

  componentDidCatch(error) {
    recordFrontendError(error, { source: 'ErrorBoundary' });
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="error-boundary-box" role="alert">
          <h2>Something went wrong</h2>
          <p>{this.state.message}</p>
          <button
            type="button"
            className="btn btn-primary"
            onClick={() => window.location.reload()}
          >
            Reload Application
          </button>
        </div>
      );
    }
    return this.props.children;
  }
}
