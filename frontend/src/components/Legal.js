// Legal Pages for LabelOS SaaS
import React from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowLeft, FileText, Shield, Cookie } from 'lucide-react';

// ============== TERMS OF SERVICE ==============
export const TermsPage = () => {
  const navigate = useNavigate();

  return (
    <div className="legal-page" data-testid="terms-page">
      <div className="legal-header">
        <button onClick={() => navigate(-1)} className="back-btn">
          <ArrowLeft size={18} />
        </button>
        <h1><FileText size={24} /> Terms of Service</h1>
      </div>

      <div className="cyber-card legal-content">
        <p className="legal-updated">Last updated: February 2026</p>

        <section>
          <h2>1. Acceptance of Terms</h2>
          <p>
            By accessing and using LabelOS ("the Service"), you agree to be bound by these Terms of Service. 
            If you do not agree to these terms, please do not use the Service.
          </p>
        </section>

        <section>
          <h2>2. Description of Service</h2>
          <p>
            LabelOS is a label management platform designed for music industry professionals. 
            The Service provides tools for managing artists, projects, partners, and documents.
          </p>
        </section>

        <section>
          <h2>3. User Accounts</h2>
          <p>
            You are responsible for maintaining the confidentiality of your account credentials. 
            You agree to notify us immediately of any unauthorized use of your account.
          </p>
        </section>

        <section>
          <h2>4. Subscription and Billing</h2>
          <p>
            Certain features require a paid subscription. Subscription fees are billed in advance on a monthly basis. 
            You may cancel your subscription at any time, but no refunds will be provided for partial months.
          </p>
        </section>

        <section>
          <h2>5. Acceptable Use</h2>
          <p>You agree not to:</p>
          <ul>
            <li>Use the Service for any illegal purpose</li>
            <li>Attempt to gain unauthorized access to the Service</li>
            <li>Interfere with or disrupt the Service</li>
            <li>Upload malicious code or content</li>
          </ul>
        </section>

        <section>
          <h2>6. Intellectual Property</h2>
          <p>
            The Service and its original content remain the exclusive property of LabelOS. 
            You retain ownership of any content you upload to the Service.
          </p>
        </section>

        <section>
          <h2>7. Limitation of Liability</h2>
          <p>
            The Service is provided "as is" without warranties of any kind. 
            We shall not be liable for any indirect, incidental, or consequential damages.
          </p>
        </section>

        <section>
          <h2>8. Contact</h2>
          <p>
            For questions about these Terms, please contact us at legal@labelos.io
          </p>
        </section>
      </div>
    </div>
  );
};

// ============== PRIVACY POLICY ==============
export const PrivacyPage = () => {
  const navigate = useNavigate();

  return (
    <div className="legal-page" data-testid="privacy-page">
      <div className="legal-header">
        <button onClick={() => navigate(-1)} className="back-btn">
          <ArrowLeft size={18} />
        </button>
        <h1><Shield size={24} /> Privacy Policy</h1>
      </div>

      <div className="cyber-card legal-content">
        <p className="legal-updated">Last updated: February 2026</p>

        <section>
          <h2>1. Information We Collect</h2>
          <p>We collect information you provide directly:</p>
          <ul>
            <li>Account information (name, email, password)</li>
            <li>Content you create (artists, projects, documents)</li>
            <li>Payment information (processed securely via Stripe)</li>
          </ul>
        </section>

        <section>
          <h2>2. How We Use Your Information</h2>
          <p>We use your information to:</p>
          <ul>
            <li>Provide and maintain the Service</li>
            <li>Process transactions and send related information</li>
            <li>Send technical notices and support messages</li>
            <li>Respond to your comments and questions</li>
          </ul>
        </section>

        <section>
          <h2>3. Data Storage</h2>
          <p>
            Your data is stored securely in MongoDB databases. We implement appropriate technical 
            and organizational measures to protect your personal data.
          </p>
        </section>

        <section>
          <h2>4. Data Sharing</h2>
          <p>
            We do not sell your personal data. We may share data with service providers 
            who assist us in operating the Service (e.g., payment processing via Stripe).
          </p>
        </section>

        <section>
          <h2>5. Your Rights</h2>
          <p>You have the right to:</p>
          <ul>
            <li>Access your personal data</li>
            <li>Correct inaccurate data</li>
            <li>Request deletion of your data</li>
            <li>Export your data</li>
          </ul>
        </section>

        <section>
          <h2>6. Data Retention</h2>
          <p>
            We retain your data as long as your account is active. 
            Upon account deletion, we will delete your data within 30 days.
          </p>
        </section>

        <section>
          <h2>7. Contact</h2>
          <p>
            For privacy-related inquiries, contact us at privacy@labelos.io
          </p>
        </section>
      </div>
    </div>
  );
};

// ============== COOKIES POLICY ==============
export const CookiesPage = () => {
  const navigate = useNavigate();

  return (
    <div className="legal-page" data-testid="cookies-page">
      <div className="legal-header">
        <button onClick={() => navigate(-1)} className="back-btn">
          <ArrowLeft size={18} />
        </button>
        <h1><Cookie size={24} /> Cookie Policy</h1>
      </div>

      <div className="cyber-card legal-content">
        <p className="legal-updated">Last updated: February 2026</p>

        <section>
          <h2>1. What Are Cookies</h2>
          <p>
            Cookies are small text files stored on your device when you visit a website. 
            They help us provide a better user experience.
          </p>
        </section>

        <section>
          <h2>2. Cookies We Use</h2>
          <p><strong>Essential Cookies:</strong></p>
          <ul>
            <li>Authentication tokens (to keep you logged in)</li>
            <li>Session cookies (for application functionality)</li>
          </ul>
          <p><strong>We do NOT use:</strong></p>
          <ul>
            <li>Third-party tracking cookies</li>
            <li>Advertising cookies</li>
            <li>Analytics cookies (unless explicitly enabled)</li>
          </ul>
        </section>

        <section>
          <h2>3. Managing Cookies</h2>
          <p>
            You can control cookies through your browser settings. Note that disabling 
            essential cookies may affect the functionality of the Service.
          </p>
        </section>

        <section>
          <h2>4. Contact</h2>
          <p>
            For questions about our cookie policy, contact us at privacy@labelos.io
          </p>
        </section>
      </div>
    </div>
  );
};

// ============== COOKIE BANNER (Only shown if analytics enabled) ==============
export const CookieBanner = ({ onAccept, onDecline }) => {
  const [visible, setVisible] = React.useState(false);
  const mountedRef = React.useRef(true);

  React.useEffect(() => {
    mountedRef.current = true;
    
    // Only show if analytics is enabled AND user hasn't chosen
    const analyticsEnabled = process.env.REACT_APP_ANALYTICS_ENABLED === 'true';
    const cookieChoice = localStorage.getItem('labelos_cookie_consent');
    
    if (analyticsEnabled && !cookieChoice) {
      // Use requestAnimationFrame for stable mounting
      requestAnimationFrame(() => {
        if (mountedRef.current) {
          setVisible(true);
        }
      });
    }
    
    return () => {
      mountedRef.current = false;
    };
  }, []);

  const handleAccept = () => {
    localStorage.setItem('labelos_cookie_consent', 'accepted');
    setVisible(false);
    onAccept?.();
  };

  const handleDecline = () => {
    localStorage.setItem('labelos_cookie_consent', 'declined');
    setVisible(false);
    onDecline?.();
  };

  // Return a placeholder div instead of null to prevent DOM manipulation issues
  if (!visible) {
    return <div data-testid="cookie-banner-placeholder" style={{ display: 'none' }} />;
  }

  return (
    <div className="cookie-banner" data-testid="cookie-banner">
      <div className="cookie-content">
        <Cookie size={20} />
        <p>
          We use cookies to improve your experience. 
          <a href="/cookies"> Learn more</a>
        </p>
      </div>
      <div className="cookie-actions">
        <button onClick={handleDecline} className="cookie-btn decline">Decline</button>
        <button onClick={handleAccept} className="cookie-btn accept">Accept</button>
      </div>
    </div>
  );
};

export default { TermsPage, PrivacyPage, CookiesPage, CookieBanner };
