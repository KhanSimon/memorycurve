import React from "react";
import { Link } from "react-router-dom";
import { useTranslation } from 'react-i18next';
import styles from "../../styles/landing.module.css";

const Footer = () => {
  const { t } = useTranslation();

  return (
    <footer className={styles.landingFooter}>
      <div className={styles.footerContent}>
        <div className={styles.footerLogo}>
          <h3>Memory Curve</h3>
          <p>{t('footer.slogan')}</p>
        </div>
        <div className={styles.footerLinks}>
          <div className={styles.footerColumn}>
            <h4>{t('footer.sections.quickLinks.title')}</h4>
            <ul>
              <li><a href="#pricing">{t('footer.sections.quickLinks.links.pricing')}</a></li>
              <li><a href="#scientific-back">{t('footer.sections.quickLinks.links.scientific')}</a></li>
              <li><a href="#faq">{t('footer.sections.quickLinks.links.faq')}</a></li>
            </ul>
          </div>
          <div className={styles.footerColumn}>
            <h4>{t('footer.sections.account.title')}</h4>
            <ul>
              <li><Link to="/login">{t('footer.sections.account.links.login')}</Link></li>
              <li><Link to="/register">{t('footer.sections.account.links.signup')}</Link></li>
            </ul>
          </div>
          <div className={styles.footerColumn}>
            <h4>{t('footer.sections.legal.title')}</h4>
            <ul>
              <li><Link to="/terms">{t('footer.sections.legal.links.terms')}</Link></li>
              <li><Link to="/privacy">{t('footer.sections.legal.links.privacy')}</Link></li>
            </ul>
          </div>
          <div className={styles.footerColumn}>
            <h4>{t('footer.sections.creator.title')}</h4>
            <ul>
              <li>
                <a 
                  href="https://github.com/KhanSimon" 
                  target="_blank" 
                  rel="noopener noreferrer"
                >
                  {t('footer.sections.creator.links.github')}
                </a>
              </li>
            </ul>
          </div>
          <div className={styles.footerColumn}>
            <h4>{t('footer.sections.contact.title')}</h4>
            <ul>
              <li><a href="mailto:support@memorycurve.fr">{t('footer.sections.contact.links.email')}</a></li>
              <li><a href="mailto:support@memorycurve.fr">{t('footer.sections.contact.links.support')}</a></li>
            </ul>
          </div>
        </div>
      </div>
      <div className={styles.footerBottom}>
        <p>{t('footer.copyright', { year: new Date().getFullYear() })}</p>
      </div>
    </footer>
  );
};

export default Footer; 