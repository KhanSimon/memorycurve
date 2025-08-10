import React from "react";
import { useTranslation } from 'react-i18next';
import styles from "../../styles/landing.module.css";

const ComparisonSection = () => {
  const { t } = useTranslation();

  return (
    <section className={styles.comparisonSection}>
      <h2>{t('comparison.title')}</h2>
      <div className={styles.comparisonContainer}>
        <div className={`${styles.comparisonCard} ${styles.without}`}>
          <h3>{t('comparison.without.title')}</h3>
          <ul>
            <li>{t('comparison.without.points.inefficient')}</li>
            <li>{t('comparison.without.points.forgetting')}</li>
            <li>{t('comparison.without.points.frustrating')}</li>
            <li>{t('comparison.without.points.motivation')}</li>
            <li>{t('comparison.without.points.procrastination')}</li>
          </ul>
        </div>
        <div className={`${styles.comparisonCard} ${styles.with}`}>
          <h3>{t('comparison.with.title')}</h3>
          <ul>
            <li>{t('comparison.with.points.scientific')}</li>
            <li>{t('comparison.with.points.longTerm')}</li>
            <li>{t('comparison.with.points.optimized')}</li>
            <li>{t('comparison.with.points.progress')}</li>
            <li>{t('comparison.with.points.motivation')}</li>
          </ul>
        </div>
      </div>
    </section>
  );
};

export default ComparisonSection; 