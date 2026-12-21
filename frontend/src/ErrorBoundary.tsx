/** NFR-12 (#444): ilova darajasidagi ErrorBoundary — kutilmagan render xatolarini tutib, o'zbekcha xabar ko'rsatadi. */
import { Component, type ReactNode } from "react";
import { t } from "./i18n";

interface Props {
  children: ReactNode;
  onReload?: () => void;
  /** O'zgarsa (masalan, yo'l) xato holati tozalanadi — bolalar qayta yaratilmaydi (fokus va holat saqlanadi). */
  resetKey?: string;
}

interface State {
  hasError: boolean;
}

export default class ErrorBoundary extends Component<Props, State> {
  state: State = { hasError: false };

  static getDerivedStateFromError(): State {
    return { hasError: true };
  }

  componentDidUpdate(prev: Props): void {
    if (this.state.hasError && prev.resetKey !== this.props.resetKey) {
      this.setState({ hasError: false });
    }
  }

  private handleReload = () => {
    this.setState({ hasError: false });
    if (this.props.onReload) {
      this.props.onReload();
    } else {
      window.location.reload();
    }
  };

  render(): ReactNode {
    if (this.state.hasError) {
      return (
        <main id="main" tabIndex={-1} className="app">
          <div className="card" role="alert">
            <h1>{t("errorBoundary.title")}</h1>
            <p className="status">{t("errorBoundary.body")}</p>
            <p className="links">
              <button
                type="button"
                className="btn btn-primary"
                onClick={this.handleReload}
              >
                {t("errorBoundary.reload")}
              </button>
            </p>
          </div>
        </main>
      );
    }
    return this.props.children;
  }
}
