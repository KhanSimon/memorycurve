import React from "react";
import { Link } from "react-router-dom";
import { useTranslation } from 'react-i18next';
import styles from "../../styles/landing.module.css";
import LanguageSwitcher from "../LanguageSwitcher";

const Header = () => {
  const { t } = useTranslation();

  return (
    <header className={styles.landingHeader}>
      <div className={styles.logoContainer}>
        <a href="#top">
          <img 
            src="/MemCurveLogo1.png" 
            alt={t('header.logo.alt')} 
            className={styles.logo} 
          />
          <h1>Memory Curve</h1>
        </a>
      </div>
      <nav className={styles.navigation}>
        <ul>
          <li><a href="#scientific-back">{t('header.navigation.scientific')}</a></li>
          <li><a href="#demo">Demo</a></li>
          <li><a href="#pricing">{t('header.navigation.pricing')}</a></li>
          <li><a href="#faq">{t('header.navigation.faq')}</a></li>
        </ul>
      </nav>
      <div className={styles.authButtons}>
        <Link to="/login" className={styles.loginButton}>{t('header.auth.login')}</Link>
      </div>
      <LanguageSwitcher />
    </header>
  );
};

export default Header; 